
import tempfile

import gradio as gr
from faster_whisper import WhisperModel
from gtts import gTTS

from helpdesk_agent import run_helpdesk_agent


# --------------------------------------------------
# 1. Load Speech Recognition Model
# --------------------------------------------------

whisper_model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)


# --------------------------------------------------
# 2. Speech-to-Text
# --------------------------------------------------

def speech_to_text(audio_path):

    if not audio_path:
        raise ValueError("Please record your question first.")

    segments, info = whisper_model.transcribe(
        audio_path,
        beam_size=5
    )

    transcription = " ".join(
        segment.text.strip()
        for segment in segments
    ).strip()

    if not transcription:
        raise ValueError("Could not recognize your speech.")

    return transcription


# --------------------------------------------------
# 3. Text-to-Speech
# --------------------------------------------------

def text_to_speech(response):

    audio_file = tempfile.NamedTemporaryFile(
        suffix=".mp3",
        delete=False
    )

    audio_path = audio_file.name
    audio_file.close()

    tts = gTTS(
        text=response,
        lang="en"
    )

    tts.save(audio_path)

    return audio_path


# --------------------------------------------------
# 4. Typed Chat
# --------------------------------------------------

async def text_chat(message, history, employee_id, role):

    history = history or []

    if not message or not message.strip():
        return history, ""

    response = await run_helpdesk_agent(
        user_query=message,
        employee_id=employee_id,
        role=role
    )

    history.append({
        "role": "user",
        "content": message
    })

    history.append({
        "role": "assistant",
        "content": response
    })

    return history, ""


# --------------------------------------------------
# 5. Voice Chat
# --------------------------------------------------

async def voice_chat(
    audio_path,
    history,
    employee_id,
    role
):

    history = history or []

    if audio_path is None:
        return (
            "Please record your question first.",
            history,
            None
        )

    try:

        transcription = speech_to_text(audio_path)

        response = await run_helpdesk_agent(
            user_query=transcription,
            employee_id=employee_id,
            role=role
        )

        response_audio = text_to_speech(response)

        history.append({
            "role": "user",
            "content": transcription
        })

        history.append({
            "role": "assistant",
            "content": response
        })

        return (
            transcription,
            history,
            response_audio
        )

    except Exception as error:

        print(f"Voice processing error: {error}")

        return (
            f"Voice processing failed: {error}",
            history,
            None
        )


# --------------------------------------------------
# 6. Gradio Application
# --------------------------------------------------

with gr.Blocks(
    title="Nexora HR & IT Helpdesk"
) as demo:

    gr.Markdown(
        """
        # Nexora Technologies
        ## HR & IT Helpdesk Assistant

        Ask questions about company policies, IT support,
        employee information and leave balances.
        """
    )

    with gr.Row():

        employee_id = gr.Textbox(
            label="Employee ID",
            value="E101"
        )

        role = gr.Dropdown(
            choices=["employee", "hr"],
            value="employee",
            label="User Role"
        )

    chatbot = gr.Chatbot(
        label="Helpdesk Conversation",
        height=400
    )

    gr.Markdown("### Text Interaction")

    with gr.Row():

        message = gr.Textbox(
            placeholder="Type your HR or IT question...",
            label="Your question",
            scale=5
        )

        send_button = gr.Button(
            "Send",
            variant="primary"
        )

    send_button.click(
        text_chat,
        inputs=[
            message,
            chatbot,
            employee_id,
            role
        ],
        outputs=[
            chatbot,
            message
        ]
    )

    message.submit(
        text_chat,
        inputs=[
            message,
            chatbot,
            employee_id,
            role
        ],
        outputs=[
            chatbot,
            message
        ]
    )

    gr.Markdown("---")
    gr.Markdown("### Voice Interaction")

    audio_input = gr.Audio(
        sources=["microphone"],
        type="filepath",
        label="Record your question"
    )

    voice_button = gr.Button(
        "Process Voice Question",
        variant="primary"
    )

    transcription_output = gr.Textbox(
        label="Recognized Speech",
        interactive=False
    )

    audio_output = gr.Audio(
        label="Spoken Assistant Response",
        type="filepath",
        autoplay=False
    )

    voice_button.click(
        voice_chat,
        inputs=[
            audio_input,
            chatbot,
            employee_id,
            role
        ],
        outputs=[
            transcription_output,
            chatbot,
            audio_output
        ]
    )




# --------------------------------------------------
# 7. Launch
# --------------------------------------------------

if __name__ == "__main__":

    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        theme=gr.themes.Soft()
    )
