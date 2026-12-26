"""Asks Azure how clearly someone said a sentence, word by word. Sarvam has nothing like it.

It listens for the English of its en-IN setting, so that an ordinary Indian accent is not marked as wrong. For en-IN it gives
scores for words, but not the names of the sounds in them.
"""

import base64
import io
import json
import wave
from dataclasses import dataclass

import httpx

LANGUAGE = "en-IN"


@dataclass(frozen=True)
class Azure:
    key: str
    region: str  # Where the Speech resource is, such as centralindia.

    @property
    def address(self) -> str:
        return f"https://{self.region}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1"


@dataclass(frozen=True)
class Said:
    word: str
    score: float  # 0 to 100.
    missed: bool = False  # Azure did not hear it at all.


async def assess(azure: Azure, sentence: str, audio: bytes, rate: int, timeout: float) -> list[Said]:
    """The words of the sentence, in order. Empty if no speech was heard. The audio is 16-bit mono."""
    wanted = {
        "ReferenceText": sentence,
        "GradingSystem": "HundredMark",
        "Granularity": "Word",
        "Dimension": "Comprehensive",
        "EnableMiscue": True,
    }
    async with httpx.AsyncClient(timeout=timeout) as web:
        response = await web.post(
            azure.address,
            params={"language": LANGUAGE, "format": "detailed"},
            headers={
                "Ocp-Apim-Subscription-Key": azure.key,
                "Pronunciation-Assessment": base64.b64encode(json.dumps(wanted).encode()).decode(),
                "Content-Type": f"audio/wav; codecs=audio/pcm; samplerate={rate}",
                "Accept": "application/json",
            },
            content=to_wav(audio, rate),
        )
    response.raise_for_status()
    return read(response.json())


def read(answer: dict) -> list[Said]:
    if answer.get("RecognitionStatus") != "Success" or not answer.get("NBest"):
        return []
    said = []
    for word in answer["NBest"][0].get("Words", []):
        # The address we use puts the scores next to the word. Azure's own library puts them one level down.
        scores = word.get("PronunciationAssessment", word)
        error = scores.get("ErrorType", "None")
        if error != "Insertion":  # A word that is not in the sentence.
            said.append(Said(word["Word"], scores.get("AccuracyScore", 0.0), error == "Omission"))
    return said


def to_wav(audio: bytes, rate: int) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(audio)
    return file.getvalue()
