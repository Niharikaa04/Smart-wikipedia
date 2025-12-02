import streamlit as st
import wikipedia
import speech_recognition as sr
from gtts import gTTS
import requests
import io

# -----------------------------
# CONFIGURE BING SEARCH API
# -----------------------------
# Create a free Bing Web Search resource in Azure and put your key here.
BING_API_KEY = "YOUR_BING_API_KEY_HERE"
BING_ENDPOINT = "https://api.bing.microsoft.com/v7.0/search"


# -----------------------------
# HELPER: SEARCH WIKIPEDIA
# -----------------------------
def search_wikipedia(query: str, sentences: int = 4):
    try:
        wikipedia.set_lang("en")
        # Find best page title
        results = wikipedia.search(query)
        if not results:
            return None, None

        page_title = results[0]
        page_summary = wikipedia.summary(page_title, sentences=sentences)
        return page_title, page_summary
    except Exception as e:
        print("Wikipedia error:", e)
        return None, None


# -----------------------------
# HELPER: FALLBACK BING SEARCH
# -----------------------------
def search_bing_snippet(query: str):
    """
    Uses Bing Web Search API to get a short snippet
    when Wikipedia doesn’t have a good answer.
    """
    if not BING_API_KEY or BING_API_KEY == "YOUR_BING_API_KEY_HERE":
        # No key – return simple message instead of crashing
        return "Bing fallback is not configured. Please set your BING_API_KEY in the code."

    try:
        headers = {"Ocp-Apim-Subscription-Key": BING_API_KEY}
        params = {"q": query, "textDecorations": True, "textFormat": "HTML", "count": 3}
        response = requests.get(BING_ENDPOINT, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

        if "webPages" in data and "value" in data["webPages"] and len(data["webPages"]["value"]) > 0:
            top = data["webPages"]["value"][0]
            name = top.get("name", "")
            snippet = top.get("snippet", "")
            url = top.get("url", "")
            formatted = f"{name}\n\n{snippet}\n\nSource: {url}"
            return formatted
        else:
            return "No relevant results found from Bing Web Search."
    except Exception as e:
        print("Bing API error:", e)
        return "There was an error while connecting to Bing Web Search API."


# -----------------------------
# HELPER: TEXT TO SPEECH
# -----------------------------
def speak_text(text: str):
    """
    Uses gTTS to convert text to speech and plays it
    directly in Streamlit as audio.
    """
    if not text:
        return
    try:
        tts = gTTS(text=text, lang="en")
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        st.audio(fp, format="audio/mp3")
    except Exception as e:
        st.warning(f"Text-to-speech error: {e}")


# -----------------------------
# HELPER: VOICE INPUT
# -----------------------------
def get_voice_input():
    """
    Uses microphone + SpeechRecognition to capture voice
    and return recognized text.
    """
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        st.info("🎙️ Listening... please speak clearly.")
        recognizer.adjust_for_ambient_noise(source, duration=0.8)
        audio = recognizer.listen(source)

    try:
        st.info("🧠 Recognizing your voice...")
        text = recognizer.recognize_google(audio)
        return text
    except sr.UnknownValueError:
        st.error("Sorry, I couldn't understand your voice. Please try again.")
    except sr.RequestError as e:
        st.error(f"Could not request results from Google Speech Recognition service; {e}")
    return None


# -----------------------------
# STREAMLIT UI
# -----------------------------
def main():
    st.set_page_config(
        page_title="AI Voice Wikipedia Assistant",
        page_icon="🎬",
        layout="centered"
    )

    st.title("🎬 AI-Powered Voice Wikipedia Assistant")
    st.caption(
        "Designed for **scriptwriters, content creators, and video editors** to quickly research topics "
        "using voice or text, with Wikipedia + Bing fallback and audio playback."
    )

    st.markdown("---")

    # Input mode
    mode = st.radio(
        "Choose input mode:",
        options=["✍️ Type your topic", "🎙️ Use voice input"],
        index=0
    )

    # Session state for query text
    if "query" not in st.session_state:
        st.session_state.query = ""

    # TEXT INPUT
    if mode == "✍️ Type your topic":
        query = st.text_input(
            "Enter a topic / concept / idea (e.g., 'solar energy for beginners', 'story of Tesla Motors', 'what is blockchain')",
            value=st.session_state.query
        )
        if query:
            st.session_state.query = query

        search_clicked = st.button("🔍 Search")

    # VOICE INPUT
    else:
        st.write("Click the button and speak your topic clearly in English.")
        if st.button("🎙️ Record from microphone"):
            captured = get_voice_input()
            if captured:
                st.success(f"Recognized: **{captured}**")
                st.session_state.query = captured

        # Show whatever we captured as current query
        query = st.text_input(
            "You can edit the recognized text if needed:",
            value=st.session_state.query
        )
        if query:
            st.session_state.query = query

        search_clicked = st.button("🔍 Search with this text")

    st.markdown("---")

    # PROCESS SEARCH
    if search_clicked:
        query = st.session_state.query.strip()
        if not query:
            st.warning("Please enter or capture a topic first.")
            return

        st.subheader(f"📚 Topic: {query}")

        with st.spinner("Fetching information from Wikipedia..."):
            title, summary = search_wikipedia(query)

        if title and summary:
            st.success(f"Wikipedia result: **{title}**")
            st.write(summary)

            # Text-to-speech
            if st.checkbox("🔊 Read this out loud"):
                speak_text(summary)

        else:
            st.warning("Couldn't find a good result on Wikipedia. Trying Bing Web Search as fallback...")
            with st.spinner("Searching the web using Bing..."):
                snippet = search_bing_snippet(query)
            st.info("🌐 Bing Web Search result:")
            st.write(snippet)

            if st.checkbox("🔊 Read Bing summary out loud"):
                speak_text(snippet)

        st.markdown("---")
        st.caption(
            "💡 Use this information as a **starting point for scripts, explainer videos, ad copy, and concept research**."
        )


if __name__ == "__main__":
    main()
