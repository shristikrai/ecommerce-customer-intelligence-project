"""Streamlit page for Olist late-delivery risk intelligence."""

from __future__ import annotations

import json
import os
from datetime import datetime, time
from pathlib import Path

import joblib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

from auth import logout_button, require_login
from components.branding import LOGO_PATH, display_app_logo


# ==========================================================
# Page Configuration and Paths
# ==========================================================

st.set_page_config(
    page_title="Delivery Risk Intelligence",
    page_icon=str(LOGO_PATH),
    layout="wide",
)

require_login()
display_app_logo()
logout_button()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = PROJECT_ROOT / "notebooks" / "delivery_risk_model.pkl"
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE)

GEMINI_MODEL = "gemini-3.5-flash-lite"

NUMERIC_FEATURES = [
    "n_items",
    "total_price",
    "total_freight",
    "avg_item_price",
    "product_weight_g",
    "product_length_cm",
    "product_height_cm",
    "product_width_cm",
    "payment_installments",
    "n_payment_methods",
    "purchase_month",
    "purchase_hour",
    "estimated_delivery_days",
    "seller_expanding_late_rate",
    "cross_state_shipping",
]

CATEGORICAL_FEATURES = [
    "purchase_weekday",
    "customer_state",
    "seller_state",
    "product_category_name_english",
    "payment_type",
]

BRAZILIAN_STATES = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO",
    "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI",
    "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
]

PRODUCT_CATEGORIES = [
    "bed_bath_table",
    "health_beauty",
    "sports_leisure",
    "furniture_decor",
    "computers_accessories",
    "housewares",
    "watches_gifts",
    "telephony",
    "garden_tools",
    "auto",
    "toys",
    "cool_stuff",
    "perfumery",
    "baby",
    "electronics",
    "stationery",
    "fashion_bags_accessories",
    "unknown",
]

PAYMENT_TYPES = [
    "credit_card",
    "boleto",
    "voucher",
    "debit_card",
]


# ==========================================================
# Resource Loading
# ==========================================================

@st.cache_resource
def load_delivery_model():
    """Load the trusted, locally trained preprocessing/model pipeline."""

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"The trained model was not found at {MODEL_PATH}"
        )

    model = joblib.load(MODEL_PATH)

    if not hasattr(model, "predict_proba"):
        raise TypeError(
            "The saved artifact does not provide predict_proba()."
        )

    return model


def get_gemini_api_key() -> str | None:
    """Get the Gemini key locally or from Streamlit deployment secrets."""

    api_key = os.getenv("GEMINI_API_KEY")

    if api_key:
        return api_key

    try:
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return None


@st.cache_resource
def get_gemini_client(api_key: str):
    """Create a reusable Gemini client."""

    return genai.Client(api_key=api_key)


# ==========================================================
# Prediction and GenAI Helpers
# ==========================================================

def classify_risk(probability: float) -> tuple[str, str]:
    """Convert a probability into a business-friendly risk band."""

    if probability >= 0.70:
        return "High", "red"

    if probability >= 0.40:
        return "Moderate", "orange"

    return "Low", "green"


def create_risk_gauge(probability: float) -> go.Figure:
    """Create a gauge showing late-delivery risk from 0% to 100%."""

    figure = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=probability * 100,
            number={"suffix": "%", "valueformat": ".1f"},
            title={"text": "Predicted late-delivery risk"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": "#282B38"},
                "steps": [
                    {"range": [0, 40], "color": "#DDF3E4"},
                    {"range": [40, 70], "color": "#FFE9BD"},
                    {"range": [70, 100], "color": "#F8D7DA"},
                ],
                "threshold": {
                    "line": {"color": "#E85D75", "width": 4},
                    "thickness": 0.8,
                    "value": probability * 100,
                },
            },
        )
    )

    figure.update_layout(
        height=300,
        margin={"l": 35, "r": 35, "t": 65, "b": 20},
    )

    return figure


def generate_delivery_messages(
    order_reference: str,
    probability: float,
    risk_level: str,
    input_row: pd.Series,
) -> dict[str, str | None]:
    """Generate an internal brief and a customer-safe message."""

    api_key = get_gemini_api_key()

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing. Add it to .env locally or "
            "to Streamlit secrets when deploying."
        )

    client = get_gemini_client(api_key)

    order_context = {
        "order_reference": order_reference,
        "predicted_risk_level": risk_level,
        "predicted_late_delivery_probability_percent": round(
            probability * 100,
            1,
        ),
        "estimated_delivery_days": int(
            input_row["estimated_delivery_days"]
        ),
        "seller_historical_late_rate_percent": round(
            float(input_row["seller_expanding_late_rate"]) * 100,
            1,
        ),
        "cross_state_shipping": bool(
            input_row["cross_state_shipping"]
        ),
        "customer_state": str(input_row["customer_state"]),
        "seller_state": str(input_row["seller_state"]),
        "total_freight": round(float(input_row["total_freight"]), 2),
        "number_of_items": int(input_row["n_items"]),
        "product_category": str(
            input_row["product_category_name_english"]
        ),
    }

    system_prompt = """
    You are a logistics operations assistant for Olist, a Brazilian
    e-commerce marketplace. You receive structured signals from a
    machine-learning model that estimates late-delivery risk.

    Return a valid JSON object with exactly these two keys:

    1. "ops_brief": Write 3-4 concise sentences for an internal
       operations analyst. Identify the order, state that the result is
       a model-estimated risk rather than a guaranteed delay, mention
       only relevant provided factors, and recommend 2-3 practical
       monitoring actions. Do not invent shipment status or causes.

    2. "customer_message": Write a reassuring message under 70 words.
       Do not mention machine learning, probability, risk scores, or
       internal analytics. Do not claim the order is already late. Do
       not promise a date, refund, or compensation. Say that the
       shipment is being monitored proactively.

    Return only the JSON object.
    """

    user_prompt = (
        "Analyze this order-risk information:\n"
        f"{json.dumps(order_context, indent=2)}"
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.3,
            max_output_tokens=450,
            response_mime_type="application/json",
        ),
    )

    try:
        output = json.loads(response.text)
    except (json.JSONDecodeError, TypeError):
        return {
            "ops_brief": response.text,
            "customer_message": None,
        }

    return {
        "ops_brief": output.get("ops_brief"),
        "customer_message": output.get("customer_message"),
    }


# ==========================================================
# Page Header
# ==========================================================

st.title("Delivery Risk Intelligence")

st.write(
    "Estimate an order's late-delivery risk using the trained XGBoost "
    "pipeline, then use Gemini to turn the score into an internal "
    "operations brief and a customer-safe message."
)

st.caption(
    "This is a decision-support demonstration using historical Olist "
    "data. A prediction is a risk estimate, not a guaranteed outcome."
)


# ==========================================================
# Load and Validate the Model
# ==========================================================

try:
    delivery_model = load_delivery_model()
except Exception as error:
    st.error("The trained delivery-risk model could not be loaded.")
    st.exception(error)
    st.stop()

with st.expander("Model status", expanded=False):
    st.success("The saved delivery-risk pipeline loaded successfully.")
    st.write("Preprocessing: `ColumnTransformer`")
    st.write("Classifier: `XGBClassifier`")
    st.write(f"Model file: `{MODEL_PATH.relative_to(PROJECT_ROOT)}`")


# ==========================================================
# Guided Prediction Form
# ==========================================================

st.subheader("1. Enter order information")

with st.form("delivery_risk_form"):
    order_reference = st.text_input(
        "Order reference",
        value="DEMO-ORDER-001",
        help="Used only to identify the prediction and generated brief.",
    )

    st.markdown("#### Order and freight")
    order_col1, order_col2, order_col3 = st.columns(3)

    with order_col1:
        n_items = st.number_input(
            "Number of items",
            min_value=1,
            max_value=100,
            value=1,
            step=1,
        )
        total_price = st.number_input(
            "Total product price (BRL)",
            min_value=0.01,
            value=100.00,
            step=10.00,
        )

    with order_col2:
        total_freight = st.number_input(
            "Total freight (BRL)",
            min_value=0.00,
            value=20.00,
            step=5.00,
        )
        estimated_delivery_days = st.number_input(
            "Promised delivery window (days)",
            min_value=1,
            max_value=120,
            value=15,
            step=1,
        )

    with order_col3:
        product_category = st.selectbox(
            "Primary product category",
            PRODUCT_CATEGORIES,
        )
        seller_late_rate_percent = st.slider(
            "Seller historical late rate (%)",
            min_value=0.0,
            max_value=100.0,
            value=8.0,
            step=0.5,
            help=(
                "Share of this seller's earlier delivered orders that "
                "arrived after their estimated dates."
            ),
        )

    st.markdown("#### Product measurements")
    product_col1, product_col2, product_col3, product_col4 = st.columns(4)

    with product_col1:
        product_weight_g = st.number_input(
            "Weight (grams)",
            min_value=0.0,
            value=1000.0,
            step=100.0,
        )

    with product_col2:
        product_length_cm = st.number_input(
            "Length (cm)",
            min_value=0.0,
            value=20.0,
            step=1.0,
        )

    with product_col3:
        product_height_cm = st.number_input(
            "Height (cm)",
            min_value=0.0,
            value=10.0,
            step=1.0,
        )

    with product_col4:
        product_width_cm = st.number_input(
            "Width (cm)",
            min_value=0.0,
            value=15.0,
            step=1.0,
        )

    st.markdown("#### Payment and purchase timing")
    payment_col1, payment_col2, payment_col3 = st.columns(3)

    with payment_col1:
        payment_type = st.selectbox(
            "Main payment type",
            PAYMENT_TYPES,
        )
        payment_installments = st.number_input(
            "Maximum installments",
            min_value=0,
            max_value=24,
            value=1,
            step=1,
        )

    with payment_col2:
        n_payment_methods = st.number_input(
            "Number of payment methods",
            min_value=1,
            max_value=10,
            value=1,
            step=1,
        )
        purchase_date = st.date_input(
            "Purchase date",
            value=datetime.now().date(),
        )

    with payment_col3:
        purchase_time = st.time_input(
            "Purchase time",
            value=time(hour=12, minute=0),
        )

    st.markdown("#### Shipping route")
    route_col1, route_col2 = st.columns(2)

    with route_col1:
        customer_state = st.selectbox(
            "Customer state",
            BRAZILIAN_STATES,
            index=BRAZILIAN_STATES.index("SP"),
        )

    with route_col2:
        seller_state = st.selectbox(
            "Seller state",
            BRAZILIAN_STATES,
            index=BRAZILIAN_STATES.index("SP"),
        )

    submitted = st.form_submit_button(
        "Predict delivery risk",
        type="primary",
        use_container_width=True,
    )


# ==========================================================
# Make and Store the Prediction
# ==========================================================

if submitted:
    purchase_timestamp = datetime.combine(
        purchase_date,
        purchase_time,
    )

    average_item_price = total_price / n_items
    cross_state_shipping = int(customer_state != seller_state)

    prediction_input = pd.DataFrame(
        [
            {
                "n_items": int(n_items),
                "total_price": float(total_price),
                "total_freight": float(total_freight),
                "avg_item_price": float(average_item_price),
                "product_weight_g": float(product_weight_g),
                "product_length_cm": float(product_length_cm),
                "product_height_cm": float(product_height_cm),
                "product_width_cm": float(product_width_cm),
                "payment_installments": int(payment_installments),
                "n_payment_methods": int(n_payment_methods),
                "purchase_month": int(purchase_timestamp.month),
                "purchase_hour": int(purchase_timestamp.hour),
                "estimated_delivery_days": int(estimated_delivery_days),
                "seller_expanding_late_rate": float(
                    seller_late_rate_percent / 100
                ),
                "cross_state_shipping": cross_state_shipping,
                "purchase_weekday": purchase_timestamp.strftime("%A"),
                "customer_state": customer_state,
                "seller_state": seller_state,
                "product_category_name_english": product_category,
                "payment_type": payment_type,
            }
        ],
        columns=NUMERIC_FEATURES + CATEGORICAL_FEATURES,
    )

    try:
        probability = float(
            delivery_model.predict_proba(prediction_input)[0, 1]
        )
    except Exception as error:
        st.error("The model could not score this order.")
        st.exception(error)
    else:
        risk_level, risk_color = classify_risk(probability)

        st.session_state.delivery_risk_result = {
            "order_reference": order_reference.strip() or "Unspecified",
            "probability": probability,
            "risk_level": risk_level,
            "risk_color": risk_color,
            "input_row": prediction_input.iloc[0].to_dict(),
        }

        st.session_state.pop("delivery_genai_output", None)


# ==========================================================
# Prediction Results
# ==========================================================

result = st.session_state.get("delivery_risk_result")

if result:
    st.divider()
    st.subheader("2. Review the prediction")

    probability = float(result["probability"])
    risk_level = str(result["risk_level"])
    risk_color = str(result["risk_color"])
    result_input = pd.Series(result["input_row"])

    result_col1, result_col2, result_col3 = st.columns([1, 1, 2])

    with result_col1:
        st.metric(
            "Late-delivery probability",
            f"{probability:.1%}",
        )

    with result_col2:
        st.markdown("Risk classification")
        st.markdown(
            f"### :{risk_color}[{risk_level} risk]"
        )

    with result_col3:
        if risk_level == "High":
            st.error(
                "Prioritize this order for operational review and "
                "proactive monitoring."
            )
        elif risk_level == "Moderate":
            st.warning(
                "Monitor this order and review it if its shipment "
                "status stops progressing."
            )
        else:
            st.success(
                "The model estimates a comparatively low risk, but "
                "normal shipment monitoring should continue."
            )

    st.plotly_chart(
        create_risk_gauge(probability),
        use_container_width=True,
    )

    with st.expander("Prediction inputs", expanded=False):
        display_input = pd.DataFrame(
            {
                "Feature": result_input.index,
                "Value": result_input.values,
            }
        )
        st.dataframe(
            display_input,
            hide_index=True,
            use_container_width=True,
        )

    st.subheader("3. Generate operational communication")

    st.write(
        "Gemini receives the risk score and a limited set of relevant "
        "order factors. It does not receive passwords, API keys, or "
        "customer-identifying information."
    )

    if st.button(
        "Generate Gemini messages",
        type="primary",
        use_container_width=True,
    ):
        try:
            with st.spinner("Generating the operations brief and customer message..."):
                generated_output = generate_delivery_messages(
                    order_reference=str(result["order_reference"]),
                    probability=probability,
                    risk_level=risk_level,
                    input_row=result_input,
                )

            st.session_state.delivery_genai_output = generated_output

        except Exception as error:
            st.error("Gemini could not generate the messages.")
            st.exception(error)

    generated_output = st.session_state.get("delivery_genai_output")

    if generated_output:
        brief_col, customer_col = st.columns(2)

        with brief_col:
            st.markdown("#### Internal operations brief")
            st.info(
                generated_output.get("ops_brief")
                or "No internal brief was generated."
            )

        with customer_col:
            st.markdown("#### Customer-facing message")
            st.success(
                generated_output.get("customer_message")
                or "No customer message was generated."
            )

        st.caption(
            "Human review is required before using a generated message "
            "in a real customer interaction."
        )

else:
    st.info(
        "Complete the form and select **Predict delivery risk** to see "
        "the model result."
    )


# ==========================================================
# Methodology Note
# ==========================================================

with st.expander("How this page works", expanded=False):
    st.markdown(
        """
        1. The form collects the same 20 checkout-time features used
           during model training.
        2. The saved pipeline applies numerical scaling and categorical
           one-hot encoding.
        3. XGBoost estimates the probability of late delivery.
        4. The probability is grouped into low, moderate, or high risk.
        5. Gemini converts selected model signals into two audiences:
           an internal operations brief and a customer-safe message.

        **Risk bands used for this demonstration**

        - Low: below 40%
        - Moderate: 40% to below 70%
        - High: 70% or above

        These thresholds are starting points and should be calibrated
        using the operational cost of false alarms and missed delays.
        """
    )
