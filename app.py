import streamlit as st
import os
import requests
import pandas as pd
from datetime import datetime
from gtts import gTTS
from streamlit_autorefresh import st_autorefresh

# Move your custom core backend modules to the top scope to guarantee stable imports
try:
    from engine_vision import extract_text_from_image, extract_text_from_pdf
    from engine_ai import get_local_response
except ImportError as e:
    st.error(f"❌ Core Engine Import Error: Make sure engine_vision.py and engine_ai.py exist in this directory. ({e})")

# ---------------- PAGE SETTINGS ----------------
st.set_page_config(
    page_title="VoxScholar Study Hub",
    page_icon="🤖",
    layout="wide"
)

# ---------------- SESSION STATE ----------------
if "is_playing_reminder" not in st.session_state:
    st.session_state.is_playing_reminder = False

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = [
        {
            "role": "assistant",
            "content": "👋 Welcome back! VoxScholar Voice Reminders are fully configured. Set a date and time in the sidebar scheduler, and I will speak out loud when it's time to study!"
        }
    ]

if "voice_alert_trigger" not in st.session_state:
    st.session_state.voice_alert_trigger = None

if "played_reminders" not in st.session_state:
    st.session_state.played_reminders = []

if "show_uploader" not in st.session_state:
    st.session_state.show_uploader = False

if "scheduler_date_input" not in st.session_state:
    st.session_state["scheduler_date_input"] = datetime.now().date()

if "scheduler_time_input" not in st.session_state:
    st.session_state["scheduler_time_input"] = datetime.now().time()

# Tracking variable to ensure the background scheduler doesn't wipe running chat computations
if "ai_processing" not in st.session_state:
    st.session_state.ai_processing = False

# --- SMART REFRESH LOCK: Pause timer if reminder plays, uploader opens, OR the AI is thinking ---
if (
    not st.session_state.is_playing_reminder 
    and not st.session_state.show_uploader 
    and not st.session_state.ai_processing
):
    st_autorefresh(interval=5000, key="reminder_checker")

# ---------------- AUDIO CACHE ----------------
if not os.path.exists("audio_cache"):
    os.makedirs("audio_cache")

# ---------------- MAKE.COM WEBHOOK ----------------
MAKE_WEBHOOK_URL = "https://hook.eu1.make.com/utj1xpmroqhldrtcdsff84ghvzduqn8r"

# ---------------- GOOGLE SHEET CSV LINK ----------------
SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vSb8qXGLO3-CyQhCf9aQkeQYOZcusXIE49AfXGg9Ve9WABKOko8IwMGgyjCvceOvSGzi1Gg77XCZxek/pub?gid=0&single=true&output=csv"


def toggle_uploader():
    st.session_state.show_uploader = not st.session_state.show_uploader
    st.rerun()


# ---------------- CHECK GOOGLE SHEET FOR DUE REMINDERS ----------------
try:
    if (
        SHEET_CSV_URL != "PASTE_YOUR_PUBLISHED_GOOGLE_SHEET_CSV_LINK_HERE"
        and not st.session_state.is_playing_reminder
        and not st.session_state.show_uploader
        and not st.session_state.ai_processing
    ):
        reminders_df = pd.read_csv(SHEET_CSV_URL)

        if not reminders_df.empty:
            reminders_df.columns = reminders_df.columns.str.strip().str.lower()
            reminders_df["execution_time"] = pd.to_datetime(reminders_df["execution_time"])
            now = datetime.now()

            due_reminders = reminders_df[
                (reminders_df["execution_time"] <= now) &
                (reminders_df["status"] == "voice_reminder_scheduled")
            ]

            if not due_reminders.empty:
                latest = due_reminders.iloc[-1]
                task_title = latest["task_title"]
                execution_time = str(latest["execution_time"])

                reminder_id = f"{task_title}_{execution_time}"

                if reminder_id not in st.session_state.played_reminders:
                    st.session_state.voice_alert_trigger = task_title
                    st.session_state.played_reminders.append(reminder_id)

except Exception as e:
    st.caption(f"ℹ️ System Sync Status: Waiting for database items... ({e})")


# ---------------- VOICE ALERT PLAYER ----------------
if st.session_state.voice_alert_trigger:
    st.session_state.is_playing_reminder = True

    alert_text = (
        f"Attention! It is now time to start your scheduled study session for: "
        f"{st.session_state.voice_alert_trigger}."
    )

    st.error(f"🚨 Active Voice Reminder: {st.session_state.voice_alert_trigger}")
    alert_audio_path = "audio_cache/active_system_reminder_alert.mp3"

    try:
        tts_alert = gTTS(text=alert_text, lang="en", tld="co.in", slow=False)
        tts_alert.save(alert_audio_path)
        st.audio(alert_audio_path, format="audio/mp3", autoplay=True)
        st.warning("🔄 Auto-refresh is temporarily paused so the audio reminder can finish playing.")

        if st.button("✅ Reminder heard"):
            st.session_state.voice_alert_trigger = None
            st.session_state.is_playing_reminder = False
            st.rerun()

    except Exception as e:
        st.caption(f"🔊 Spoken reminder audio generation failed: {str(e)}")
        st.session_state.is_playing_reminder = False


# ---------------- SIDEBAR CONTROLS ----------------
with st.sidebar:
    st.title("⚙️ Workspace Controls")
    st.info("🟢 Local AI Engine: Connected")

    st.subheader("🤖 Brain Settings")
    selected_model = st.selectbox("AI Brain Module:", options=["llama3", "phi3"], index=0)

    st.write("---")

    st.subheader("🗣️ Custom Voice Selection")
    voice_option = st.selectbox(
        "Choose Tutor Character Voice:",
        options=[
            {"name": "👩‍🏫 Beatrice (British Accent)", "lang": "en", "tld": "co.uk"},
            {"name": "👩‍⚕️ Clara (American Accent)", "lang": "en", "tld": "com"},
            {"name": "👩‍💻 Ananya (Indian Accent)", "lang": "en", "tld": "co.in"},
            {"name": "👩‍🎨 Elena (Spanish Accent)", "lang": "es", "tld": "es"},
            {"name": "👩‍🔬 Priyanka (Hindi Accent)", "lang": "hi", "tld": "co.in"}
        ],
        format_func=lambda x: x["name"],
        index=0
    )

    speed_mode = st.selectbox(
        "Select Playback Speed Mode:",
        options=["🐢 Slow/Accessible Mode", "⚡ Standard Study Mode"],
        index=1
    )

    slow_pace = True if "🐢" in speed_mode else False

    st.write("---")

    st.subheader("📅 Calendar Voice Scheduler")

    reminder_title = st.text_input(
        "Study Topic/Task:",
        value="Review Engineering Graphics",
        key="rem_title"
    )

    col_date, col_time = st.columns(2)

    with col_date:
        st.date_input("Pick Date:", key="scheduler_date_input")

    with col_time:
        st.time_input("Set Clock Time:", key="scheduler_time_input", step=60)

    if st.button("🚀 Set Voice Reminder", use_container_width=True):
        chosen_date = st.session_state["scheduler_date_input"]
        chosen_time = st.session_state["scheduler_time_input"]

        target_datetime = datetime.combine(chosen_date, chosen_time)
        formatted_timestamp = target_datetime.strftime("%Y-%m-%d %H:%M:%S")

        payload = {
            "task_title": reminder_title,
            "execution_time": formatted_timestamp,
            "status": "voice_reminder_scheduled"
        }

        try:
            response = requests.post(MAKE_WEBHOOK_URL, json=payload, timeout=5)

            if response.status_code == 200:
                st.success(f"☁️ Scheduled! Target time: {formatted_timestamp}")
                st.rerun()
            else:
                st.warning(f"⚠️ Webhook sent, response code: {response.status_code}")

        except Exception as e:
            st.error(f"❌ Cloud Connection Error: {str(e)}")

    st.write("---")
    st.caption("🔒 Core Architecture: Local TTS Audio Engine + Make.com + Google Sheets Reminder Sync.")


# ---------------- MAIN APP DISPLAY ----------------
st.title("🤖 VoxScholar: AI Study Companion")
st.markdown("#### *An intelligent, interactive local ecosystem designed for assistive student learning.*")
st.write("---")

chat_container = st.container()

with chat_container:
    for idx, message in enumerate(st.session_state.chat_messages):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            if message["role"] == "assistant":
                v_name = voice_option["lang"] + "_" + voice_option["tld"] + f"_{slow_pace}"
                final_audio_path = f"audio_cache/speech_{idx}_{v_name}.mp3"

                if os.path.exists(final_audio_path):
                    st.audio(final_audio_path, format="audio/mp3")
                else:
                    clean_speech_text = (
                        message["content"]
                        .replace("**", "")
                        .replace("#", "")
                        .replace("`", "")
                    )

                    try:
                        tts = gTTS(
                            text=clean_speech_text,
                            lang=voice_option["lang"],
                            tld=voice_option["tld"],
                            slow=slow_pace
                        )
                        tts.save(final_audio_path)
                        st.audio(final_audio_path, format="audio/mp3")
                    except Exception as e:
                        st.caption(f"🔊 Audio synthesis unavailable: {str(e)}")


# ---------------- INPUT DOCK ----------------
input_dock = st.container()

with input_dock:
    st.write("---")

    if st.session_state.show_uploader:
        st.caption("📁 VoxScholar Document Attachment Dock")

        uploaded_file = st.file_uploader(
            "Upload files:",
            type=["pdf", "png", "jpg", "jpeg"],
            label_visibility="collapsed"
        )

        if uploaded_file is not None:
            file_type = uploaded_file.name.split(".")[-1].lower()

            if "last_processed_file" not in st.session_state or st.session_state.last_processed_file != uploaded_file.name:
                st.session_state.ai_processing = True

                with st.spinner("Extracting document data arrays..."):
                    if file_type == "pdf":
                        extracted_document_text = extract_text_from_pdf(uploaded_file)
                    else:
                        extracted_document_text = extract_text_from_image(uploaded_file)

                st.session_state.chat_messages.append(
                    {"role": "user", "content": f"📎 Attached File: {uploaded_file.name}"}
                )

                note_prompt = f"""
System Notification: The user has uploaded a file reference.
Content follows:

{extracted_document_text}

Review this content and provide a brief summary to let the user know it's successfully loaded.
"""

                with st.spinner("AI Companion is reading document structures..."):
                    try:
                        temp_history = st.session_state.chat_messages + [
                            {"role": "user", "content": note_prompt}
                        ]
                        ai_reply = get_local_response(temp_history, target_model=selected_model)
                        st.session_state.chat_messages.append({"role": "assistant", "content": f"{ai_reply}"})
                    except Exception as e:
                        st.error(f"Engine Error: {str(e)}")
                    finally:
                        st.session_state.ai_processing = False

                st.session_state.last_processed_file = uploaded_file.name
                st.session_state.show_uploader = False
                st.rerun()

    col_btn, col_text = st.columns([1, 14])

    with col_btn:
        st.button(
            "📎",
            on_click=toggle_uploader,
            use_container_width=True,
            help="Toggle attachment module"
        )

    with col_text:
        user_input = st.chat_input(
            "Type a concept question or follow up on your document here...",
            key="inline_chat_input"
        )


# ---------------- CHAT RESPONSE ----------------
if user_input:
    # Flip processing flag to freeze the refresh timer immediately
    st.session_state.ai_processing = True
    
    with chat_container:
        with st.chat_message("user"):
            st.markdown(user_input)

    st.session_state.chat_messages.append({"role": "user", "content": user_input})

    with chat_container:
        with st.chat_message("assistant"):
            with st.spinner("Analyzing study modules..."):
                try:
                    ai_reply = get_local_response(
                        st.session_state.chat_messages,
                        target_model=selected_model
                    )
                    st.markdown(ai_reply)
                    st.session_state.chat_messages.append({"role": "assistant", "content": ai_reply})
                except Exception as e:
                    st.error(f"Engine Error: {str(e)}")
                finally:
                    # Release the refresh timer lock once response is fully saved
                    st.session_state.ai_processing = False
                    
    st.rerun()