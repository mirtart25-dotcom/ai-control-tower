import streamlit as st

def check_password():
    def password_entered():
        if st.session_state["password"] == "GLANIT2026":
            st.session_state["password_correct"] = True
            del st.session_state["password"]
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        st.markdown("### 🗼 AI Control Tower")
        st.text_input("🔐 Код доступа", type="password",
                      on_change=password_entered, key="password")
        st.caption("Демо-доступ для инвестора")
        return False
    elif not st.session_state["password_correct"]:
        st.markdown("### 🗼 AI Control Tower")
        st.text_input("🔐 Код доступа", type="password",
                      on_change=password_entered, key="password")
        st.error("❌ Неверный код. Попробуйте ещё раз.")
        return False
    else:
        return True
