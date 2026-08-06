import hmac

import streamlit as st

from components.branding import LOGO_PATH


# ==========================================================
# Initialize Authentication
# ==========================================================

def initialize_authentication() -> None:
    """
    Create authentication-related session-state values.
    """

    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if "username" not in st.session_state:
        st.session_state.username = None


# ==========================================================
# Verify Login Credentials
# ==========================================================

def verify_login(username: str, password: str) -> bool:
    """
    Compare entered credentials with credentials stored
    in Streamlit secrets.
    """

    stored_username = str(st.secrets["login"]["username"])
    stored_password = str(st.secrets["login"]["password"])

    username_matches = hmac.compare_digest(
        username.strip(),
        stored_username,
    )

    password_matches = hmac.compare_digest(
        password,
        stored_password,
    )

    return username_matches and password_matches


# ==========================================================
# Login Page
# ==========================================================

def login_page() -> None:
    """
    Display the login page and process submitted credentials.
    """

    initialize_authentication()

    st.markdown(
        """
        <style>
            [data-testid="stSidebar"] {
                display: none;
            }

            [data-testid="collapsedControl"] {
                display: none;
            }

            .block-container {
                padding-top: 5rem;
                padding-bottom: 3rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    left_space, login_column, right_space = st.columns(
        [1, 2.8, 1]
    )

    with login_column:
        login_logo_column, login_title_column = st.columns(
            [1, 4],
            vertical_alignment="center",
        )

        with login_logo_column:
            if LOGO_PATH.exists():
                st.image(
                    str(LOGO_PATH),
                    width=140,
                )
            else:
                st.warning(
                    f"Logo file was not found at: {LOGO_PATH}"
                )

        with login_title_column:
            st.markdown(
                """
                <h1 style="
                    font-size: 42px;
                    line-height: 1.2;
                    color: #282B38;
                    margin: 0;
                ">
                    E-Commerce Customer<br>
                    Intelligence Platform
                </h1>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            """
            <p style="
                text-align: center;
                color: #6B7280;
                font-size: 20px;
                margin-top: 25px;
                margin-bottom: 40px;
            ">
                Sign in to access the analytics dashboard
            </p>
            """,
            unsafe_allow_html=True,
        )

        with st.form(
            "login_form",
            clear_on_submit=False,
        ):
            username = st.text_input(
                "Username",
                placeholder="Enter your username",
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
            )

            submitted = st.form_submit_button(
                "Log in",
                use_container_width=True,
                type="primary",
            )

        if submitted:
            if not username or not password:
                st.warning(
                    "Please enter both your username and password."
                )

            elif verify_login(username, password):
                st.session_state.authenticated = True
                st.session_state.username = username.strip()

                st.success("Login successful.")
                st.rerun()

            else:
                st.error("Incorrect username or password.")


# ==========================================================
# Require Login
# ==========================================================

def require_login() -> None:
    """
    Stop a dashboard page from loading unless the user
    has successfully logged in.
    """

    initialize_authentication()

    if not st.session_state.authenticated:
        st.warning(
            "You must log in before accessing this page."
        )
        st.stop()


# ==========================================================
# Logout Button
# ==========================================================

def logout_button() -> None:
    """
    Display a logout button in the sidebar.
    """

    initialize_authentication()

    if st.session_state.authenticated:
        st.sidebar.markdown("---")

        username = st.session_state.username or "User"

        st.sidebar.caption(
            f"Signed in as **{username}**"
        )

        if st.sidebar.button(
            "Log out",
            use_container_width=True,
        ):
            st.session_state.authenticated = False
            st.session_state.username = None
            st.rerun()