document.addEventListener("DOMContentLoaded", () => {
    const reader = document.getElementById("storyReader");

    const storyPages = [...document.querySelectorAll(".story-page")];
    const sentencePages = [...document.querySelectorAll(".sentence-page")];

    const previousButton = document.getElementById("previousPage");
    const nextButton = document.getElementById("nextPage");
    const volumeButton = document.getElementById("volumeButton");

    const progressFill = document.getElementById("progressFill");
    const progressTrack = document.getElementById("progressTrack");
    const pageCounter = document.getElementById("pageCounter");

    const micButton = document.getElementById("microphoneButton");
    const micButtonText = document.getElementById("micButtonText");
    const micStatus = document.getElementById("listeningStatus");
    const recognitionPopup = document.getElementById("recognitionPopup");
    const sentenceDisplay = document.getElementById("sentenceDisplay");
    const exitButton = document.getElementById("exitReader");
    const readerModal = document.getElementById("readerModal");
    const readerModalArt = document.getElementById("readerModalArt");
    const readerModalEyebrow = document.getElementById("readerModalEyebrow");
    const readerModalTitle = document.getElementById("readerModalTitle");
    const readerModalMessage = document.getElementById("readerModalMessage");
    const readerModalQuiz = document.getElementById("readerModalQuiz");
    const readerModalDashboard = document.getElementById("readerModalDashboard");
    const readerModalRetry = document.getElementById("readerModalRetry");
    const readerModalExit = document.getElementById("readerModalExit");
    const readerModalStay = document.getElementById("readerModalStay");

    let readingSessionId = null;
    let readingSessionCompleted = false;
    let microphoneStream = null;
    let pageNarrationAudio = null;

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

    // Automatically play each page's narration only once per reader visit.
    // Manual sentence/speaker clicks can still replay the narration anytime.
    const pagesWithPlayedNarration = new Set();

    function stopPageNarration() {
        if (!pageNarrationAudio) return;
        pageNarrationAudio.pause();
        pageNarrationAudio.currentTime = 0;
        pageNarrationAudio = null;
    }

    function playPageNarration(pageIndex, automatic = false) {
        const audioUrl = storyPages[pageIndex]?.dataset.narrationAudio;

        // Do not automatically replay a page that has already played.
        if (automatic && pagesWithPlayedNarration.has(pageIndex)) {
            return;
        }

        stopPageNarration();

        // Recorded narration replaces AI/browser TTS for story paragraphs.
        if (!audioUrl) {
            if (!automatic) {
                showRecognitionPopup('No recorded narration is available for this page yet. 💛');
            }
            return;
        }

        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }

        pageNarrationAudio = new Audio(audioUrl);
        pageNarrationAudio.preload = "auto";
        pageNarrationAudio.volume = narrationVolume;
        pageNarrationAudio.muted = isMuted;

        const audioBeingPlayed = pageNarrationAudio;

        audioBeingPlayed.play()
            .then(() => {
                // Mark the page only after the browser successfully starts playback.
                pagesWithPlayedNarration.add(pageIndex);
            })
            .catch(error => {
                console.error("Page narration playback error:", error);

                if (!automatic) {
                    showRecognitionPopup('I could not play the narration. Please try again. 💛');
                } else {
                    console.info(
                        "Automatic narration may be blocked until the child interacts with the page."
                    );
                }
            });
    }

    function showReaderModal(title, message) {
        readerModalTitle.textContent = title;
        readerModalMessage.textContent = message;
        readerModal.showModal();
    }

    function showExitModal() {
        readerModalEyebrow.textContent = "BEFORE YOU GO";
        readerModalArt.src = readerModal.dataset.exitImage;
        readerModalQuiz.hidden = true;
        readerModalDashboard.hidden = true;
        readerModalRetry.hidden = true;
        readerModalExit.hidden = false;
        readerModalStay.textContent = "Keep reading";

        const exitUrl = new URL(exitButton.href);
        if (readingSessionId) {
            exitUrl.searchParams.set("reading_session_id", readingSessionId);
        }
        readerModalExit.href = exitUrl.toString();

        showReaderModal(
            "Leave this story?",
            "You can come back and keep reading whenever you're ready."
        );
    }

    function showFinishModal() {
        const hasQuiz = reader.dataset.hasQuiz === "true";
        const canTakeQuiz =
            hasQuiz && readingSessionCompleted && Boolean(readingSessionId);

        readerModalEyebrow.textContent = "STORY COMPLETE";
        readerModalArt.src = readerModal.dataset.finishImage;
        readerModalQuiz.hidden = !canTakeQuiz;
        readerModalDashboard.hidden = false;
        readerModalRetry.hidden = false;
        readerModalExit.hidden = true;
        readerModalStay.textContent = "Keep reading";
        readerModalDashboard.href = reader.dataset.dashboardUrl;

        if (canTakeQuiz) {
            const quizUrl = new URL(reader.dataset.quizUrl, window.location.href);
            quizUrl.searchParams.set("reading_session_id", readingSessionId);
            readerModalQuiz.href = quizUrl.toString();
        }

        let message;
        if (canTakeQuiz) {
            message = "You finished reading! Your quiz is ready if you'd like to try it.";
        } else if (hasQuiz) {
            message = "Finish reading the last page to unlock this story's quiz. You can try the story again or choose another one.";
        } else {
            message = "This story doesn't have a quiz yet. You can try reading it again or choose another story.";
        }

        showReaderModal("Great job finishing the story!", message);
    }

    function leaveReader() {
        stopPageNarration();

        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }

        if (microphoneStream) {
            microphoneStream.getTracks().forEach(track => track.stop());
        }
    }

    if (exitButton) {
        exitButton.addEventListener("click", event => {
            event.preventDefault();
            showExitModal();
        });
    }

    readerModalExit.addEventListener("click", leaveReader);
    readerModalQuiz.addEventListener("click", leaveReader);
    readerModalDashboard.addEventListener("click", leaveReader);
    readerModalStay.addEventListener("click", () => readerModal.close());
    readerModalRetry.addEventListener("click", () => window.location.reload());

    if (!reader || storyPages.length === 0) {
        return;
    }

    let currentPage = 0;
    let isMuted = false;

    // Load saved narration volume from child settings.
    const narrationVolume = Math.min(
        1,
        Math.max(0, Number(document.body.dataset.narrationVolume ?? 70) / 100)
    );
    
    let hasCompletedRecording = false;
    let successAudioContext = null;

    // Unlock audio directly from the microphone button interaction.
    // Awaiting resume ensures the context is ready before speech recognition starts.
    async function unlockSuccessAudio() {
        const AudioContextClass =
            window.AudioContext || window.webkitAudioContext;

        if (!AudioContextClass) {
            console.warn("This browser does not support the success sound.");
            return false;
        }

        try {
            if (!successAudioContext || successAudioContext.state === "closed") {
                successAudioContext = new AudioContextClass();
            }

            if (successAudioContext.state !== "running") {
                await successAudioContext.resume();
            }

            const ready = successAudioContext.state === "running";
            if (!ready) {
                console.warn("Success sound audio context is not running:", successAudioContext.state);
            }
            return ready;
        } catch (error) {
            console.warn("Could not unlock success sound:", error);
            return false;
        }
    }

    // A short, gentle three-note chime for positive reading feedback.
    // Resume the context here too because recognition results arrive later,
    // after the microphone button's original user interaction.
    function playSuccessSound() {
        if (isMuted) return;

        const AudioContextClass =
            window.AudioContext || window.webkitAudioContext;

        if (!AudioContextClass) {
            console.warn("This browser does not support the success sound.");
            return;
        }

        try {
            if (!successAudioContext || successAudioContext.state === "closed") {
                successAudioContext = new AudioContextClass();
            }

            const playChime = () => {
                if (isMuted) return;
                if (!successAudioContext || successAudioContext.state !== "running") {
                    console.warn("Success feedback was reached, but audio is not running:",
                        successAudioContext?.state || "unavailable");
                    return;
                }

                const notes = [523.25, 659.25, 783.99];
                const startTime = successAudioContext.currentTime + 0.04;

                notes.forEach((frequency, index) => {
                    const oscillator = successAudioContext.createOscillator();
                    const gain = successAudioContext.createGain();
                    const noteStart = startTime + index * 0.15;
                    const noteEnd = noteStart + 0.34;

                    oscillator.type = "sine";
                    oscillator.frequency.setValueAtTime(frequency, noteStart);
                    gain.gain.setValueAtTime(0.0001, noteStart);
                    gain.gain.exponentialRampToValueAtTime(0.10, noteStart + 0.04);
                    gain.gain.exponentialRampToValueAtTime(0.0001, noteEnd);

                    oscillator.connect(gain);
                    gain.connect(successAudioContext.destination);
                    oscillator.start(noteStart);
                    oscillator.stop(noteEnd + 0.03);
                });
            };

            if (successAudioContext.state === "suspended") {
                successAudioContext.resume().then(playChime).catch(error => {
                    console.warn("Could not resume success sound audio:", error);
                });
            } else {
                playChime();
            }
        } catch (error) {
            console.warn("Could not play success sound:", error);
        }
    }

    const totalPages = storyPages.length;

    // =====================================
    // DAY 10 - READING SESSION CONNECTION
    // =====================================

    let readingSessionPromise = null;
    let attemptSaved = false;
    let recordingStartedAt = null;

    // Remember the latest saved attempt for each story page.
    const latestAttemptIdsByPage = new Map();

    // Keep the highest valid accuracy reached on each page during this session.
    const bestAccuracyByPage = new Map();

    // Remember attempts that are currently being saved.
    const attemptSavePromisesByPage = new Map();

    // =====================================
    // DAY 10 - UNCERTAIN RECOGNITION
    // =====================================

    // Store low-confidence speech recognition results
    // for the current recording only.
    let uncertainRecognitionEvents = [];

    // Create a reading session only once.
    async function startReadingSession() {

        if (readingSessionId) {
            return true;
        }

        // If a request is already running, wait for it.
        if (readingSessionPromise) {
            return readingSessionPromise;
        }

        readingSessionPromise = (async () => {

            const startUrl = reader.dataset.startUrl;
            const csrfToken = document.querySelector(
                "#readingSessionForm [name=csrfmiddlewaretoken]"
            )?.value;

            try {
                const response = await fetch(startUrl, {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": csrfToken,
                        "Content-Type": "application/json"
                    },
                    credentials: "same-origin"
                });

                if (!response.ok) {
                    throw new Error("Could not create reading session.");
                }

                const data = await response.json();

                readingSessionId = data.session_id;

                console.log(
                    "Reading session created:",
                    readingSessionId
                );

                return true;

            } catch (error) {
                console.error("Reading session error:", error);

                micStatus.textContent =
                    "Unable to start your reading session. Please try again. 💛";

                return false;

            } finally {
                readingSessionPromise = null;
            }

        })();

        return readingSessionPromise;
    }

    // Save one completed reading attempt.
    async function saveReadingAttempt(
        expectedSentence,
        recognizedSentence,
        accuracy,
        pageIndex = currentPage,
        durationSeconds = 0
    ) {

        const currentStoryPage = storyPages[pageIndex];
        const pageId = currentStoryPage?.dataset.pageId;
        const pageKey = String(pageId || pageIndex);

        if (attemptSaved) {
            return attemptSavePromisesByPage.get(pageKey) || null;
        }

        if (!readingSessionId) {
            console.error("Cannot save attempt: no reading session exists.");
            return null;
        }

        const attemptUrl = reader.dataset.attemptUrl;

        const csrfToken = document.querySelector(
            "#readingSessionForm [name=csrfmiddlewaretoken]"
        )?.value;

        // Prevent assistance from being attached to an older attempt.
        latestAttemptIdsByPage.delete(pageKey);

        // Prepare word-level records for this reading attempt.
        const assistedWords = assistedWordsByPage.get(pageIndex) || new Set();

        const wordRecords = expectedSentence
            .split(/\s+/)
            .filter(Boolean)
            .map(word => {
                const normalizedWord = word.trim().toLowerCase();
                const receivedAssistance = assistedWords.has(normalizedWord);

                return {
                    word: word,
                    was_difficult: receivedAssistance,
                    received_assistance: receivedAssistance,
                    self_corrected: false,
                    attempt_count: 1
                };
            });

        // Keep a snapshot so another recording cannot change these records.
        const uncertainRecognitionsForAttempt = [
            ...uncertainRecognitionEvents
        ];

        attemptSaved = true;

        const savePromise = (async () => {

            try {
                const response = await fetch(attemptUrl, {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": csrfToken,
                        "Content-Type": "application/json"
                    },
                    credentials: "same-origin",
                    body: JSON.stringify({
                        session_id: readingSessionId,
                        page_id: pageId ? Number(pageId) : null,
                        expected_text: expectedSentence,
                        recognized_text: recognizedSentence,
                        accuracy: accuracy,
                        duration_seconds: durationSeconds,
                        word_records: wordRecords,

                        // DAY 10: Send uncertain speech recognition events.
                        uncertain_recognitions: uncertainRecognitionsForAttempt
                    })
                });

                const data = await response.json();

                if (!response.ok || !data.success) {
                    throw new Error(
                        data.message || "Could not save reading attempt."
                    );
                }

                // Store the attempt ID so assistance can use it.
                latestAttemptIdsByPage.set(
                    pageKey,
                    data.attempt_id
                );

                console.log(
                    "Reading attempt saved:",
                    data.attempt_id
                );

                console.log(
                    "Word records saved:",
                    data.word_records_saved
                );

                console.log(
                    "Possible reading errors saved:",
                    data.reading_errors_saved
                );

                console.log(
                    "Uncertain recognition events saved:",
                    data.uncertain_recognitions_saved
                );

                return data.attempt_id;

            } catch (error) {
                attemptSaved = false;

                console.error("Reading attempt saving error:", error);

                micStatus.textContent =
                    "Your reading was recorded, but saving failed. Please try again.";

                return null;
            }

        })();

        // Keep the promise so assistance can wait for the attempt to save.
        attemptSavePromisesByPage.set(pageKey, savePromise);

        return savePromise;
    }

    // =====================================
    // DAY 10 - COMPLETE READING SESSION
    // =====================================

    async function saveAttemptAndCompleteIfFinal(
        expectedSentence,
        recognizedSentence,
        accuracy,
        pageIndex,
        durationSeconds
    ) {

        // Save each valid reading attempt separately.
        // Completing the session is deferred until the child taps Finish story,
        // so the child can retry the final page and improve the best score.
        if (readingSessionCompleted) {
            return null;
        }

        return await saveReadingAttempt(
            expectedSentence,
            recognizedSentence,
            accuracy,
            pageIndex,
            durationSeconds
        );
    }

    // Complete the session only when the child chooses to finish the story.
    async function completeReadingSession() {

        if (readingSessionCompleted) {
            return true;
        }

        const finalPageIndex = totalPages - 1;
        const finalPage = storyPages[finalPageIndex];
        const finalPageId = finalPage?.dataset.pageId;
        const finalPageKey = String(finalPageId || finalPageIndex);

        // A valid attempt must exist for the final page before completion.
        if (
            !finalPageId ||
            !bestAccuracyByPage.has(finalPageKey) ||
            !latestAttemptIdsByPage.get(finalPageKey)
        ) {
            showRecognitionPopup(
                "Read this last page first, then you can finish your story. 💛"
            );
            return false;
        }

        const completeUrl = reader.dataset.completeUrl;
        const csrfToken = document.querySelector(
            "#readingSessionForm [name=csrfmiddlewaretoken]"
        )?.value;

        try {
            const response = await fetch(completeUrl, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "Content-Type": "application/json"
                },
                credentials: "same-origin",
                body: JSON.stringify({
                    session_id: readingSessionId,
                    page_id: Number(finalPageId)
                })
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(
                    data.message || "Could not complete reading session."
                );
            }

            readingSessionCompleted = true;

            console.log(
                "Reading session completed:",
                readingSessionId
            );

            micStatus.textContent =
                "You finished the whole story! Amazing work! 🌟";

            showRecognitionPopup(
                "Hooray! You finished the story! Great reading! 🎉"
            );

            return true;

        } catch (error) {
            console.error("Reading session completion error:", error);

            micStatus.textContent =
                "Your reading was saved, but we couldn't finish the session. Please try again. 💛";

            showRecognitionPopup(
                "I couldn't finish saving your story just yet. Please try again. 💛"
            );

            return false;
        }
    }

    // =====================================
    // DAY 10 - SAVE READING ASSISTANCE
    // =====================================

    async function saveReadingAssistance(
        word,
        pageId,
        wordElement
    ) {

        // Prevent duplicate requests from the same word button.
        if (
            wordElement.dataset.assistanceSaved === "true" ||
            wordElement.dataset.assistanceSaving === "true"
        ) {
            return;
        }

        const pageKey = String(pageId || currentPage);

        wordElement.dataset.assistanceSaving = "true";

        const assistanceUrl = reader.dataset.assistanceUrl;

        const csrfToken = document.querySelector(
            "#readingSessionForm [name=csrfmiddlewaretoken]"
        )?.value;

        try {

            // Wait if the reading attempt is still being saved.
            const pendingSave = attemptSavePromisesByPage.get(pageKey);

            if (pendingSave) {
                await pendingSave;
            }

            // Get the saved attempt ID for this page.
            const attemptId = latestAttemptIdsByPage.get(pageKey);

            if (!attemptId) {
                throw new Error(
                    "No saved reading attempt was found for this page."
                );
            }

            const response = await fetch(assistanceUrl, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "Content-Type": "application/json"
                },
                credentials: "same-origin",
                body: JSON.stringify({
                    attempt_id: attemptId,
                    word: word
                })
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(
                    data.message || "Could not save reading assistance."
                );
            }

            wordElement.dataset.assistanceSaved = "true";

            console.log(
                "Reading assistance saved:",
                data.word,
                "Attempt:",
                attemptId
            );

        } catch (error) {

            console.error("Reading assistance saving error:", error);

            showRecognitionPopup(
                "I couldn't save that help just now. Please try again. 💛"
            );

        } finally {
            delete wordElement.dataset.assistanceSaving;
        }
    }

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
        if (index < 0 || index >= totalPages) return;

        currentPage = index;
        hasCompletedRecording = false;

        stopPageNarration();

        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }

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

        if (progressTrack) {
            progressTrack.setAttribute("aria-valuenow", String(Math.round(progress)));
        }

        if (pageCounter) {
            pageCounter.textContent =
                `Page ${index + 1} of ${totalPages}`;
        }

        previousButton.disabled = index === 0;
        nextButton.disabled = false;
        nextButton.setAttribute(
            "aria-label",
            index === totalPages - 1 ? "Finish story" : "Next page"
        );

        document.querySelectorAll(".story-sentence").forEach(sentence => {
            sentence.classList.remove("highlighted");
        });

        // Play this page's recorded narration automatically the first time
        // the child opens it. Later visits won't trigger another auto-play.
        playPageNarration(index, true);
    }

    previousButton.addEventListener("click", () => {
        showPage(currentPage - 1);
    });

    nextButton.addEventListener("click", async () => {
        if (currentPage === totalPages - 1) {
            const completed = await completeReadingSession();

            if (completed) {
                showFinishModal();
            }

            return;
        }

        showPage(currentPage + 1);
    });

    // After the child finishes recording, tapping the reader's side edges
    // navigates backward (left) or forward (right).
    const readerCard = reader.querySelector(".reader-card");

    if (readerCard) {
        readerCard.addEventListener("click", event => {
            if (!hasCompletedRecording) return;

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

    // Volume button: mute/unmute narration without stopping playback.
    if (volumeButton) {
        volumeButton.addEventListener("click", () => {
            isMuted = !isMuted;

            if (pageNarrationAudio) {
                pageNarrationAudio.muted = isMuted;
            }

            volumeButton.classList.toggle("is-muted", isMuted);
            // The supplied HTML uses a plain emoji inside the button.
            volumeButton.textContent = isMuted ? "🔇" : "🔊";
            volumeButton.setAttribute(
                "aria-label",
                isMuted ? "Unmute narration" : "Mute narration"
            );
            volumeButton.setAttribute(
                "title",
                isMuted ? "Unmute narration" : "Mute narration"
            );
        });
    }

    // Browser text-to-speech is reserved for reading assistance words.
    function speakSentence(text) {
        stopPageNarration();
        if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) {
            showRecognitionPopup("Audio reading is not supported in this browser.");
            return;
        }

        window.speechSynthesis.cancel();

        const utterance = new SpeechSynthesisUtterance(text.trim());
        utterance.lang = "en-US";
        utterance.rate = 0.85;
        utterance.volume = isMuted ? 0 : narrationVolume;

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
            playPageNarration(currentPage);
        });

        sentence.addEventListener("keydown", event => {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                highlightSentence();
                playPageNarration(currentPage);
            }
        });

        if (speakButton) {
            speakButton.addEventListener("click", event => {
                event.stopPropagation();
                highlightSentence();
                playPageNarration(currentPage);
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
            return {
                accuracy: 0,
                expectedCount: expectedWords.length,
                recognizedCount: recognizedWords.length
            };
        }

        const distance = Array.from(
            { length: expectedWords.length + 1 },
            () => Array(recognizedWords.length + 1).fill(0)
        );

        for (let i = 0; i <= expectedWords.length; i++) {
            distance[i][0] = i;
        }

        for (let j = 0; j <= recognizedWords.length; j++) {
            distance[0][j] = j;
        }

        for (let i = 1; i <= expectedWords.length; i++) {
            for (let j = 1; j <= recognizedWords.length; j++) {
                const cost =
                    expectedWords[i - 1] === recognizedWords[j - 1] ? 0 : 1;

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

        return {
            accuracy,
            expectedCount: expectedWords.length,
            recognizedCount: recognizedWords.length
        };
    }

    /* =====================================
       DAY 8 - GENTLE READING ASSISTANCE
    ===================================== */

    const hintButton = document.getElementById("showReadingHint");
    // The current HTML uses plain button text (no .reading-assistance-label span).
    // Support both the current design and versions that include the label span.
    const hintButtonLabel = hintButton?.querySelector(".reading-assistance-label");
    const readingHint = document.getElementById("readingHint");

    function setHintButtonLabel(label) {
        if (!hintButton) return;

        if (hintButtonLabel) {
            hintButtonLabel.textContent = label;
        } else {
            hintButton.textContent = label === "Help me read"
                ? "💛 Help me read"
                : "← Back to sentence";
        }
    }

    // Track words that received assistance on each story page.
    let assistedWordsByPage = new Map();

    let readingAttempts = 0;
    let isHintOpen = false;

    function hideReadingHint() {
        isHintOpen = false;

        if (hintButton) {
            hintButton.hidden = true;
            setHintButtonLabel("Help me read");
            hintButton.setAttribute("aria-expanded", "false");
        }

        if (sentenceDisplay) {
            sentenceDisplay.hidden = false;
        }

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
            const wordElement = document.createElement("button");
            wordElement.type = "button";
            wordElement.className = "hint-word";
            wordElement.textContent = word;
            wordElement.setAttribute("aria-label", `Hear the word ${word}`);

            wordElement.addEventListener("click", () => {

                // Keep the original word pronunciation feature.
                speakSentence(wordElement.textContent);

                // Also track the word that received assistance.
                const pageId = storyPages[currentPage]?.dataset.pageId;

                const assistedWord = wordElement.textContent
                    .trim()
                    .toLowerCase();

                if (!assistedWordsByPage.has(currentPage)) {
                    assistedWordsByPage.set(currentPage, new Set());
                }

                assistedWordsByPage.get(currentPage).add(assistedWord);

                // Save the assistance for this reading attempt.
                saveReadingAssistance(
                    wordElement.textContent,
                    pageId,
                    wordElement
                );
            });

            wordContainer.appendChild(wordElement);
        });

        readingHint.appendChild(wordContainer);

        // Assistance takes the sentence page's place in the reading area.
        if (sentenceDisplay) sentenceDisplay.hidden = true;

        readingHint.hidden = false;
        isHintOpen = true;

        if (hintButton) {
            setHintButtonLabel("Back to sentence");
            hintButton.setAttribute("aria-expanded", "true");
        }
    }

    if (hintButton) {
        hintButton.addEventListener("click", () => {
            if (isHintOpen) {
                isHintOpen = false;

                if (sentenceDisplay) {
                    sentenceDisplay.hidden = false;
                }

                if (readingHint) {
                    readingHint.hidden = true;
                }

                setHintButtonLabel("Help me read");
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
                const recognitionResult = event.results[i];
                const speechResult = recognitionResult[0];
                const transcript = speechResult.transcript;

            if (recognitionResult.isFinal) {
                const spokenWords = transcript
                      .trim()
                    .split(/\s+/)
                    .filter(Boolean);

                finalTranscript += transcript + " ";

                    // DAY 10: Capture low-confidence final recognition results.
                    const confidence = speechResult.confidence;

                    console.log(
                         "Speech recognition confidence:",
                        confidence,
                         "Recognized:",
                        transcript.trim()
                    );

                    if (
                        typeof confidence === "number" &&
                        Number.isFinite(confidence) &&
                        confidence >= 0 &&
                        confidence < 0.60
                    ) {
                        uncertainRecognitionEvents.push({
                            recognized_text: transcript.trim(),
                            confidence: confidence
                        });

                        console.log(
                            "Uncertain recognition detected:",
                            transcript.trim(),
                            "Confidence:",
                            confidence
                        );
                    }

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
                recordingStartedAt = null;

                clearTimeout(recognitionRestartTimer);

                micButton.classList.remove("is-listening");
                micButtonText.textContent = "Microphone";

                micStatus.textContent = "Please allow microphone access.";

                showRecognitionPopup("Please allow microphone access.");

                return;
            }

            // Silence is normal while a child pauses to think or sound out a word.
            if (event.error === "no-speech" || event.error === "aborted") return;

            micStatus.textContent =
                "Keep reading at your own pace. I'll keep listening. 💛";
        };

        recognition.onend = async () => {
            isRecognitionActive = false;

            // Restart an individual browser session if it ends during a child's pause.
            if (isListening && !userRequestedStop) {
                clearTimeout(recognitionRestartTimer);

                recognitionRestartTimer = setTimeout(() => {
                    if (!isListening || userRequestedStop) return;

                    try {
                        recognition.start();
                    } catch (error) {
                        console.warn(
                            "Speech recognition restart was not accepted:",
                            error
                        );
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

            const completedPageIndex = currentPage;

           // Calculate how long the child spent reading.
            const durationSeconds = recordingStartedAt
               ? Math.max(
                   0,
                   Math.round((Date.now() - recordingStartedAt) / 1000)
               )
               : 0;

            recordingStartedAt = null;

            const expectedSentence = getExpectedSentence();
            const recognizedSentence = finalTranscript.trim();

            // An empty transcript is a recognition failure, not a 0% reading score.
            // Let the child retry this same sentence without saving a failed attempt.
            if (!recognizedSentence) {

                micStatus.textContent =
                    "Ready when you are! You can try the same sentence again. 🌟";

                showRecognitionPopup(
                    "I couldn't hear that clearly. Let's try again! 😊"
                );

                if (hintButton) {
                    hintButton.hidden = false;
                }

                return;
            }

            const result = calculateReadingAccuracy(
                expectedSentence,
                recognizedSentence
            );

            const accuracy = result.accuracy;

            // A very short transcript is likely an incomplete recognition result.
            // Ask for another try instead of scoring it as a definite reading mistake.
            if (
                result.recognizedCount <
                Math.max(1, Math.ceil(result.expectedCount * 0.3))
            ) {

                micStatus.textContent =
                    "I may not have heard the whole sentence. Let's try again. 💛";

                showRecognitionPopup(
                    "I couldn't hear the whole sentence. Let's try again! 😊",
                    recognizedSentence
                );

                if (hintButton) {
                    hintButton.hidden = false;
                }

                return;
            }

            // Track the best valid score for this page across all retries.
            const pageIdForBestScore =
                storyPages[completedPageIndex]?.dataset.pageId;
            const pageKeyForBestScore =
                String(pageIdForBestScore || completedPageIndex);

            const previousBestAccuracy =
                bestAccuracyByPage.get(pageKeyForBestScore) ?? 0;

            const bestAccuracy = Math.max(previousBestAccuracy, accuracy);

            bestAccuracyByPage.set(pageKeyForBestScore, bestAccuracy);

            console.log(
                `Page ${completedPageIndex + 1} accuracy:`,
                accuracy,
                `Best accuracy:`,
                bestAccuracy
            );

            // Save a normal completed reading attempt.
            if (accuracy >= 80) {
                playSuccessSound();
                readingAttempts = 0;
                hideReadingHint();

                micStatus.textContent =
                    "Ready for the next page? 🌟";

                showRecognitionPopup(
                    `You did amazing! Your best accuracy for this sentence is ${bestAccuracy}%. 🌟`,
                    recognizedSentence
                );

            } else if (accuracy >= 60) {
                playSuccessSound();
                readingAttempts = 0;
                hideReadingHint();

                micStatus.textContent =
                    "Wonderful effort! Ready for the next page? 💛";

                showRecognitionPopup(
                    `Great job! Your best accuracy for this sentence is ${bestAccuracy}%. 💛`,
                    recognizedSentence
                );

            } else if (accuracy >= 40) {
                readingAttempts++;

                micStatus.textContent =
                    "You're getting there! Let's practice together. 😊";

                showRecognitionPopup(
                    `You're getting there! Your best accuracy so far is ${bestAccuracy}%. Let's practice a few words together. 😊`,
                    recognizedSentence
                );

                if (hintButton) {
                    hintButton.hidden = false;
                }

            } else {
                readingAttempts++;

                micStatus.textContent =
                    "That's okay! I can help you read. 💛";

                showRecognitionPopup(
                    `That's okay! Your best accuracy so far is ${bestAccuracy}%. Let's read it together. 💛`,
                    recognizedSentence
                );

                if (hintButton) {
                    hintButton.hidden = false;
                }
            }

            micStatus.textContent +=
                " Tap the left or right edge of the reader to change pages.";

            await saveAttemptAndCompleteIfFinal(
                expectedSentence,
                recognizedSentence,
                accuracy,
                completedPageIndex,
                durationSeconds
            );
        };

        // =====================================
        // DAY 10 - START READING SESSION
        // =====================================

        micButton.addEventListener("click", async () => {
            // Stop recording if the child is already listening.
            if (isListening) {
                userRequestedStop = true;

                clearTimeout(recognitionRestartTimer);

                micButtonText.textContent = "Finishing...";

                micStatus.textContent =
                    "Great! Let's check your reading. 🌟";

                if (isRecognitionActive) {
                    recognition.stop();
                } else {
                    recognition.onend();
                }

                return;
            }

            // Stop any story narration as soon as the child starts the mic.
            // This must happen before the async session setup so the two never overlap.
            stopPageNarration();
            if ("speechSynthesis" in window) {
                window.speechSynthesis.cancel();
            }

            // Unlock audio while this click still has user activation.
            await unlockSuccessAudio();

            // Create the reading session first.
            micButton.disabled = true;

            micStatus.textContent =
                "Preparing your reading session... 💛";

            const sessionStarted = await startReadingSession();

            micButton.disabled = false;

            if (!sessionStarted) {
                return;
            }

            // Continue with the existing speech recognition.
            finalTranscript = "";

            // Start a fresh uncertainty collection for this recording.
            uncertainRecognitionEvents = [];

            recordingStartedAt = Date.now();
            userRequestedStop = false;
            hasCompletedRecording = false;
            isListening = true;

            // Allow this new recording to be saved separately.
            attemptSaved = false;

            // Do not associate new assistance with an older attempt.
            const activePageId = storyPages[currentPage]?.dataset.pageId;
            const activePageKey = String(activePageId || currentPage);

            latestAttemptIdsByPage.delete(activePageKey);
            attemptSavePromisesByPage.delete(activePageKey);

            if (recognizedText) {
                recognizedText.textContent = "Listening...";
            }

            micButton.classList.add("is-listening");
            micButtonText.textContent = "Stop Listening";

            micStatus.textContent =
                "Read at your own pace. Tap Stop when you're finished. 🎤";

            try {
                recognition.start();

            } catch (error) {
                isListening = false;
                recordingStartedAt = null;

                micButton.classList.remove("is-listening");
                micButtonText.textContent = "Microphone";

                micStatus.textContent =
                    "Please wait a moment and try again.";

                console.warn(
                    "Could not start speech recognition:",
                    error
                );
            }
        });
    }

    showPage(0);
});
