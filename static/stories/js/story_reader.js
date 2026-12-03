

document.addEventListener("DOMContentLoaded", () => {
    const reader = document.getElementById("storyReader");

    const storyPages = [...document.querySelectorAll(".story-page")];
    const sentencePages = [...document.querySelectorAll(".sentence-page")];

    const previousButton = document.getElementById("previousPage");
    const nextButton = document.getElementById("nextPage");
    const pauseButton = document.getElementById("pauseReader");

    const progressFill = document.getElementById("progressFill");
    const pageCounter = document.getElementById("pageCounter");

    const micButton = document.getElementById("microphoneButton");
    const micButtonText = document.getElementById("micButtonText");
    const micStatus = document.getElementById("listeningStatus");
    const recognitionPopup = document.getElementById("recognitionPopup");
    const sentenceDisplay = document.getElementById("sentenceDisplay");

    let popupTimeout = null;

    function showRecognitionPopup(message, transcript = "") {
        if (!recognitionPopup) return;

        recognitionPopup.replaceChildren();

        /*
        if (transcript) {
            const transcriptLine = document.createElement("p");
            transcriptLine.className = "recognition-transcript";
            transcriptLine.textContent = `You said: “${transcript}”`;
            recognitionPopup.appendChild(transcriptLine);
        }
        */

        const feedback = document.createElement("p");
        feedback.className = "recognition-feedback";
        feedback.textContent = message;
        recognitionPopup.appendChild(feedback);

        recognitionPopup.hidden = false;
        recognitionPopup.classList.remove("show");
        requestAnimationFrame(() => recognitionPopup.classList.add("show"));

        clearTimeout(popupTimeout);
        popupTimeout = setTimeout(() => {
            recognitionPopup.classList.remove("show");
            setTimeout(() => {
                recognitionPopup.hidden = true;
            }, 250);
        }, 3800);
    }

    const exitButton = document.getElementById("exitReader");

    if (!reader || storyPages.length === 0) {
        return;
    }

    let currentPage = 0;
    let isPaused = false;
    let microphoneStream = null;
    let hasCompletedRecording = false;

    const totalPages = storyPages.length;

    // Scroll the reader into view when the page opens.
    function centerReader() {
        reader.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });
    }

    window.addEventListener("load", () => {
        setTimeout(centerReader, 200);
    });

    function showPage(index) {
        if (isPaused) return;
        if (index < 0 || index >= totalPages) return;

        currentPage = index;
        hasCompletedRecording = false;
        if ("speechSynthesis" in window) window.speechSynthesis.cancel();
        if (recognitionPopup) recognitionPopup.hidden = true;

        // Reset reading assistance for the new page.
        readingAttempts = 0;
        hideReadingHint();

        if (recognizedText) {
            recognizedText.textContent =
                "Your recognized words will appear here.";
        }

        finalTranscript = "";

        storyPages.forEach((page, i) => {
            page.classList.toggle("active", i === index);
        });

        sentencePages.forEach((page, i) => {
            page.classList.toggle("active", i === index);
        });

        // Update the single progress bar.
        const progress = ((index + 1) / totalPages) * 100;

        if (progressFill) {
            progressFill.style.width = `${progress}%`;
        }

        if (pageCounter) {
            pageCounter.textContent =
                `Page ${index + 1} of ${totalPages}`;
        }

        previousButton.disabled = index === 0;
        nextButton.disabled = index === totalPages - 1;

        document.querySelectorAll(".story-sentence").forEach(sentence => {
            sentence.classList.remove("highlighted");
        });
    }

    previousButton.addEventListener("click", () => {
        showPage(currentPage - 1);
    });

    nextButton.addEventListener("click", () => {
        showPage(currentPage + 1);
    });

    // After the child finishes recording, tapping the reader's side edges
    // navigates backward (left) or forward (right).
    const readerCard = reader.querySelector(".reader-card");
    if (readerCard) {
        readerCard.addEventListener("click", event => {
            if (!hasCompletedRecording || isPaused) return;

            // Keep sentence audio, help words, and controls working normally.
            if (event.target.closest("button, a, input, textarea, select, .story-sentence")) {
                return;
            }

            const bounds = readerCard.getBoundingClientRect();
            const tapX = event.clientX - bounds.left;
            const sideZone = bounds.width * 0.20;

            if (tapX <= sideZone) {
                showPage(currentPage - 1);
            } else if (tapX >= bounds.width - sideZone) {
                showPage(currentPage + 1);
            }
        });
    }

    // Pause / resume
    pauseButton.addEventListener("click", () => {
        isPaused = !isPaused;

        pauseButton.textContent = isPaused ? "▶" : "II";
        pauseButton.setAttribute(
            "aria-label",
            isPaused ? "Resume reading" : "Pause reading"
        );

        previousButton.disabled =
            isPaused || currentPage === 0;

        nextButton.disabled =
            isPaused || currentPage === totalPages - 1;

        micStatus.textContent = isPaused
            ? "Reading paused. Take your time! 😊"
            : "Let's continue reading! 🌟";
    });

    // Sentence highlighting and browser text-to-speech.
    function speakSentence(text) {
        if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) {
            showRecognitionPopup("Audio reading is not supported in this browser.");
            return;
        }

        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text.trim());
        utterance.lang = "en-US";
        utterance.rate = 0.85;
        window.speechSynthesis.speak(utterance);
    }

    document.querySelectorAll(".sentence-row").forEach(row => {
        const sentence = row.querySelector(".story-sentence");
        const speakButton = row.querySelector(".sentence-speak-button");
        if (!sentence) return;

        function highlightSentence() {
            document.querySelectorAll(".story-sentence").forEach(item => {
                item.classList.remove("highlighted");
            });
            sentence.classList.add("highlighted");
        }

        sentence.addEventListener("click", () => {
            highlightSentence();
            speakSentence(sentence.textContent);
        });

        sentence.addEventListener("keydown", event => {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                highlightSentence();
                speakSentence(sentence.textContent);
            }
        });

        if (speakButton) {
            speakButton.addEventListener("click", event => {
                event.stopPropagation();
                highlightSentence();
                speakSentence(sentence.textContent);
            });
        }
    });

    
/* =====================================
   DAY 6 - AI SPEECH RECOGNITION
===================================== */

const SpeechRecognition =
    window.SpeechRecognition ||
    window.webkitSpeechRecognition;

const recognizedText = document.getElementById("recognizedText");

let recognition = null;
let isListening = false;
let userRequestedStop = false;
let isRecognitionActive = false;
let recognitionRestartTimer = null;
let finalTranscript = "";

/* =====================================
   DAY 7 - READING FEEDBACK
===================================== */

// Get the sentence the child is currently reading.
function getExpectedSentence() {
    const currentSentencePage = sentencePages[currentPage];

    if (!currentSentencePage) {
        return "";
    }

    const sentences = currentSentencePage.querySelectorAll(
        ".story-sentence"
    );

    return [...sentences]
        .map(sentence => sentence.textContent.trim())
        .join(" ");
}

// Make both sentences easier to compare.
function normalizeText(text) {
    return text
        .toLowerCase()
        .replace(/[.,!?;:'"“”‘’]/g, "")
        .replace(/\s+/g, " ")
        .trim();
}

// Compare expected and recognized words while allowing small recognition errors.
function calculateReadingAccuracy(expected, recognized) {
    const expectedWords = normalizeText(expected).split(" ").filter(Boolean);
    const recognizedWords = normalizeText(recognized).split(" ").filter(Boolean);

    if (!expectedWords.length || !recognizedWords.length) {
        return { accuracy: 0, expectedCount: expectedWords.length, recognizedCount: recognizedWords.length };
    }

    const distance = Array.from(
        { length: expectedWords.length + 1 },
        () => Array(recognizedWords.length + 1).fill(0)
    );

    for (let i = 0; i <= expectedWords.length; i++) distance[i][0] = i;
    for (let j = 0; j <= recognizedWords.length; j++) distance[0][j] = j;

    for (let i = 1; i <= expectedWords.length; i++) {
        for (let j = 1; j <= recognizedWords.length; j++) {
            const cost = expectedWords[i - 1] === recognizedWords[j - 1] ? 0 : 1;
            distance[i][j] = Math.min(
                distance[i - 1][j] + 1,
                distance[i][j - 1] + 1,
                distance[i - 1][j - 1] + cost
            );
        }
    }

    const edits = distance[expectedWords.length][recognizedWords.length];
    const accuracy = Math.max(0, Math.round(
        ((expectedWords.length - edits) / expectedWords.length) * 100
    ));

    return { accuracy, expectedCount: expectedWords.length, recognizedCount: recognizedWords.length };
}

// =======================================================

/* =====================================
   DAY 8 - GENTLE READING ASSISTANCE
===================================== */

const hintButton = document.getElementById("showReadingHint");
const readingHint = document.getElementById("readingHint");

let readingAttempts = 0;
let isHintOpen = false;

function hideReadingHint() {
    isHintOpen = false;
    if (hintButton) {
        hintButton.hidden = true;
        hintButton.textContent = "💛 Help me read";
        hintButton.setAttribute("aria-expanded", "false");
    }
    if (sentenceDisplay) sentenceDisplay.hidden = false;
    if (readingHint) {
        readingHint.hidden = true;
        readingHint.textContent = "";
    }
}

function showReadingHint() {
    const expectedSentence = getExpectedSentence();

    if (!readingHint || !expectedSentence) {
        return;
    }

    // Clear any previous hint.
    readingHint.textContent = "";

    const message = document.createElement("p");
    message.textContent = "Let's read it together:";
    readingHint.appendChild(message);

    // Display the sentence one word at a time.
    const wordContainer = document.createElement("div");
    wordContainer.className = "hint-words";

    const words = expectedSentence.split(/\s+/);

    words.forEach(word => {
        // Use a real button so each word works with touch, mouse,
        // and keyboard (Enter/Space) for accessible text-to-speech.
        const wordElement = document.createElement("button");
        wordElement.type = "button";
        wordElement.className = "hint-word";
        wordElement.textContent = word;
        wordElement.setAttribute("aria-label", `Hear the word ${word}`);

        wordElement.addEventListener("click", () => {
            speakSentence(wordElement.textContent);
        });

        wordContainer.appendChild(wordElement);
    });

    readingHint.appendChild(wordContainer);

    // Assistance takes the sentence page's place in the reading area.
    if (sentenceDisplay) sentenceDisplay.hidden = true;
    readingHint.hidden = false;
    isHintOpen = true;
    if (hintButton) {
        hintButton.textContent = "← Back to sentence";
        hintButton.setAttribute("aria-expanded", "true");
    }
}

if (hintButton) {
    hintButton.addEventListener("click", () => {
        if (isHintOpen) {
            isHintOpen = false;
            if (sentenceDisplay) sentenceDisplay.hidden = false;
            if (readingHint) readingHint.hidden = true;
            hintButton.textContent = "💛 Help me read";
            hintButton.setAttribute("aria-expanded", "false");
        } else {
            showReadingHint();
        }
    });
}
//=======================================================

if (!SpeechRecognition) {
    micButton.disabled = true;
    micButtonText.textContent = "Not Supported";

    micStatus.textContent =
        "Speech recognition is not supported in this browser.";
} else {
    recognition = new SpeechRecognition();

    recognition.lang = "en-US";
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
        isRecognitionActive = true;
        isListening = true;

        micButton.classList.add("is-listening");
        micButtonText.textContent = "Stop Listening";

        micStatus.textContent =
            "I'm listening. Read the sentence! 🎤";
    };

    recognition.onresult = event => {
        let interimTranscript = "";

        for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0].transcript;

            if (event.results[i].isFinal) {
                finalTranscript += transcript + " ";
            } else {
                interimTranscript += transcript;
            }
        }

        if (recognizedText) {
            recognizedText.textContent =
                (finalTranscript + interimTranscript).trim();
        }
    };

    recognition.onerror = event => {
        console.error("Speech recognition error:", event.error);

        if (event.error === "not-allowed" || event.error === "service-not-allowed") {
            isListening = false;
            userRequestedStop = false;
            clearTimeout(recognitionRestartTimer);
            micButton.classList.remove("is-listening");
            micButtonText.textContent = "Microphone";
            micStatus.textContent = "Please allow microphone access.";
            showRecognitionPopup("Please allow microphone access.");
            return;
        }

        // Silence is normal while a child pauses to think or sound out a word.
        if (event.error === "no-speech" || event.error === "aborted") return;

        micStatus.textContent = "Keep reading at your own pace. I'll keep listening. 💛";
    };

    recognition.onend = () => {
        isRecognitionActive = false;

        // Restart an individual browser session if it ends during a child's pause.
        if (isListening && !userRequestedStop) {
            clearTimeout(recognitionRestartTimer);
            recognitionRestartTimer = setTimeout(() => {
                if (!isListening || userRequestedStop || isPaused) return;
                try {
                    recognition.start();
                } catch (error) {
                    console.warn("Speech recognition restart was not accepted:", error);
                }
            }, 500);
            return;
        }

        isListening = false;
        clearTimeout(recognitionRestartTimer);
        micButton.classList.remove("is-listening");
        micButtonText.textContent = "Microphone";

        if (!userRequestedStop) return;
        userRequestedStop = false;
        hasCompletedRecording = true;

        const expectedSentence = getExpectedSentence();
        const recognizedSentence = finalTranscript.trim();

        if (!recognizedSentence) {
            micStatus.textContent = "Ready when you are! 🌟";
            showRecognitionPopup("I couldn't hear that clearly. Let's try again! 😊");
            micStatus.textContent += " You can tap the left or right edge to change pages.";
            return;
        }

        const result = calculateReadingAccuracy(expectedSentence, recognizedSentence);
        const accuracy = result.accuracy;

        // A very short transcript may mean the microphone missed the recording.
        if (result.recognizedCount < Math.max(1, Math.ceil(result.expectedCount * 0.3))) {
            micStatus.textContent = "I may not have heard the whole sentence. 💛";
            showRecognitionPopup("I might have missed some words. Let's try recording once more! 😊", recognizedSentence);
            micStatus.textContent += " You can tap the left or right edge to change pages.";
            return;
        }

        if (accuracy >= 80) {
            readingAttempts = 0;
            hideReadingHint();
            micStatus.textContent = "Ready for the next page? 🌟";
            showRecognitionPopup(`You did amazing! Great reading! 🌟 `, recognizedSentence);
        } else if (accuracy >= 60) {
            readingAttempts = 0;
            hideReadingHint();
            micStatus.textContent = "Wonderful effort! Ready for the next page? 💛";
            showRecognitionPopup(`Great job! You read most of the words! 💛 `, recognizedSentence);
        } else if (accuracy >= 40) {
            readingAttempts++;
            micStatus.textContent = "You're getting there! Let's practice together. 😊";
            showRecognitionPopup(`You're getting there! Let's practice a few words together. 😊 `, recognizedSentence);
            if (hintButton) hintButton.hidden = false;
        } else {
            readingAttempts++;
            micStatus.textContent = "That's okay! I can help you read. 💛";
            showRecognitionPopup(`That's okay! Let's read it together. 💛 `, recognizedSentence);
            if (hintButton) hintButton.hidden = false;
        }

        micStatus.textContent += " Tap the left or right edge of the reader to change pages.";
    };

    micButton.addEventListener("click", () => {
        if (isListening) {
            userRequestedStop = true;
            clearTimeout(recognitionRestartTimer);
            micButtonText.textContent = "Finishing...";
            micStatus.textContent = "Great! Let's check your reading. 🌟";

            if (isRecognitionActive) {
                recognition.stop();
            } else {
                recognition.onend();
            }
            return;
        }

        if (isPaused) {
            micStatus.textContent = "Please resume reading first.";
            return;
        }

        finalTranscript = "";
        userRequestedStop = false;
        hasCompletedRecording = false;
        isListening = true;

        if (recognizedText) recognizedText.textContent = "Listening...";

        micButton.classList.add("is-listening");
        micButtonText.textContent = "Stop Listening";
        micStatus.textContent = "Read at your own pace. Tap Stop when you're finished. 🎤";

        try {
            recognition.start();
        } catch (error) {
            isListening = false;
            micButton.classList.remove("is-listening");
            micButtonText.textContent = "Microphone";
            micStatus.textContent = "Please wait a moment and try again.";
            console.warn("Could not start speech recognition:", error);
        }
    });
}


    // Exit confirmation
    exitButton.addEventListener("click", event => {
        const confirmed = window.confirm(
            "Do you want to leave this story? 😊"
        );

        if (!confirmed) {
            event.preventDefault();
            return;
        }

        if (microphoneStream) {
            microphoneStream.getTracks().forEach(track => track.stop());
        }
    });

    showPage(0);
});
