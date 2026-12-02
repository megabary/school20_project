/**
 * Reading aloud with the voices of the device, and short sound effects.
 *
 * The text of a question may mix Arabic and English: each part is read with a voice
 * of its language, and the parts no voice of the device can read are skipped.
 */

const SYMBOLS = {
    en: { "+": " plus ", "-": " minus ", "×": " times ", "÷": " divided by ", "=": " equals " },
    ar: { "+": " زائد ", "-": " ناقص ", "×": " ضرب ", "÷": " على ", "=": " يساوي " },
};
const LATIN_RUN = /[A-Za-z]+(?:['’ -]+[A-Za-z]+)*/g;
const HAS_ARABIC = /[؀-ۿ]/;
const READABLE = /[\p{L}\p{N}]/u;

function findVoice(lang) {
    const voices = window.speechSynthesis?.getVoices() || [];
    return (
        voices.find((voice) => voice.lang.replace("_", "-").startsWith(`${lang}-`) && voice.localService) ||
        voices.find((voice) => voice.lang.replace("_", "-").startsWith(lang))
    );
}

function speakable(text, lang) {
    let result = text.replace(/\?|؟/g, " ");
    for (const [symbol, word] of Object.entries(SYMBOLS[lang])) {
        result = result.replaceAll(symbol, word);
    }
    // emoji and other pictures are not read
    result = result.replace(/[\p{Extended_Pictographic}️‍]/gu, " ");
    return READABLE.test(result) ? result.replace(/\s+/g, " ").trim() : "";
}

/**
 * Return the parts of ``text`` to read, as [{ lang, text, voice }].
 */
export function splitForSpeech(text) {
    const arabicVoice = findVoice("ar");
    const englishVoice = findVoice("en");
    // a part with neither Arabic nor English letters, such as "5 + 2 = ?", is read in
    // the language of the question, or in English when there is no Arabic voice
    const fallback = HAS_ARABIC.test(text) && arabicVoice ? "ar" : "en";
    const parts = [];
    const push = (chunk, lang) => {
        lang = lang || (HAS_ARABIC.test(chunk) ? "ar" : fallback);
        const voice = lang === "ar" ? arabicVoice : englishVoice;
        const spoken = voice && speakable(chunk, lang);
        if (spoken) {
            parts.push({ lang, text: spoken, voice });
        }
    };
    let last = 0;
    for (const match of text.matchAll(LATIN_RUN)) {
        push(text.slice(last, match.index));
        push(match[0], "en");
        last = match.index + match[0].length;
    }
    push(text.slice(last));
    return parts;
}

export function canSpeak(text) {
    return Boolean(window.speechSynthesis) && splitForSpeech(text).length > 0;
}

let currentAudio = null;

export function stopSpeaking() {
    window.speechSynthesis?.cancel();
    currentAudio?.pause();
    currentAudio = null;
}

/**
 * Read ``text`` aloud, or play ``audioUrl`` when the question has a recording.
 */
export function speak(text, audioUrl = false) {
    stopSpeaking();
    if (audioUrl) {
        currentAudio = new Audio(audioUrl);
        return currentAudio.play().catch(() => {});
    }
    for (const part of splitForSpeech(text)) {
        const utterance = new SpeechSynthesisUtterance(part.text);
        utterance.voice = part.voice;
        utterance.lang = part.voice.lang;
        utterance.rate = 0.85;
        window.speechSynthesis.speak(utterance);
    }
}

/** Load the voices: some browsers list them only after a first request. */
export function loadVoices() {
    if (!window.speechSynthesis || window.speechSynthesis.getVoices().length) {
        return Promise.resolve();
    }
    return new Promise((resolve) => {
        window.speechSynthesis.addEventListener("voiceschanged", resolve, { once: true });
        setTimeout(resolve, 2000);
    });
}

const EFFECTS = {
    correct: [
        [523.25, 0, 0.12],
        [783.99, 0.12, 0.2],
    ],
    wrong: [
        [220, 0, 0.18],
        [174.61, 0.18, 0.28],
    ],
    mastered: [
        [523.25, 0, 0.12],
        [659.25, 0.12, 0.12],
        [783.99, 0.24, 0.12],
        [1046.5, 0.36, 0.4],
    ],
};
let audioContext = null;

/**
 * Play a short sound effect: "correct", "wrong" or "mastered".
 */
export function playEffect(name) {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (!AudioContext) {
        return;
    }
    audioContext ||= new AudioContext();
    const start = audioContext.currentTime;
    for (const [frequency, delay, duration] of EFFECTS[name]) {
        const oscillator = audioContext.createOscillator();
        const gain = audioContext.createGain();
        oscillator.type = name === "wrong" ? "triangle" : "sine";
        oscillator.frequency.value = frequency;
        gain.gain.setValueAtTime(0.0001, start + delay);
        gain.gain.exponentialRampToValueAtTime(0.25, start + delay + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, start + delay + duration);
        oscillator.connect(gain).connect(audioContext.destination);
        oscillator.start(start + delay);
        oscillator.stop(start + delay + duration + 0.05);
    }
}
