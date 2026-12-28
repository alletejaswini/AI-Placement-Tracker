import streamlit as st
from google import genai
from google.genai import errors


# GEMINI MODEL
MODEL_NAME = "gemini-3.1-flash-lite"


# GENERATE AI RESPONSE
def generate_response(prompt):

    try:
        api_key = st.secrets["gemini"]["api_key"]

        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        if response.text:
            return response.text

        st.warning("No response received from Gemini.")
        return None

    except (KeyError, FileNotFoundError):
        st.error("Gemini API key is missing.")
        return None

    except errors.APIError as error:

        if error.code == 429:
            st.warning(
                "API quota or rate limit reached. Try again later."
            )

        elif error.code in (401, 403):
            st.error("Check your Gemini API credentials.")

        else:
            st.error(f"Gemini API error: {error.code}")

        return None

    except Exception:
        st.error("AI service is currently unavailable.")
        return None


# TEST GEMINI CONNECTION
if __name__ == "__main__":

    st.title("🤖 Gemini API Test")

    if st.button("Test Gemini AI"):

        with st.spinner("Generating AI response..."):

            result = generate_response(
                "Give three placement preparation tips "
                "for a third-year CSE AI and ML student."
            )

            if result:
                st.success("Gemini AI connected successfully!")
                st.write(result)