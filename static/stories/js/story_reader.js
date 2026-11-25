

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

    const exitButton = document.getElementById("exitReader");

    if (!reader || storyPages.length === 0) {
        return;
    }

    let currentPage = 0;
    let isPaused = false;
    let microphoneStream = null;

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

    // Sentence highlighting
    document.querySelectorAll(".story-sentence").forEach(sentence => {
        function highlightSentence() {
            document.querySelectorAll(".story-sentence").forEach(item => {
                item.classList.remove("highlighted");
            });

            sentence.classList.add("highlighted");
        }

        sentence.addEventListener("click", highlightSentence);

        sentence.addEventListener("keydown", event => {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                highlightSentence();
            }
        });
    });

    // Microphone
    micButton.addEventListener("click", async () => {
        if (microphoneStream) {
            microphoneStream.getTracks().forEach(track => track.stop());
            microphoneStream = null;

            micButton.classList.remove("is-listening");
            micButtonText.textContent = "Microphone";
            micStatus.textContent = "Microphone is off. 🌟";

            return;
        }

        if (!navigator.mediaDevices?.getUserMedia) {
            micStatus.textContent =
                "Microphone is not supported in this browser.";
            return;
        }

        try {
            microphoneStream = await navigator.mediaDevices.getUserMedia({
                audio: true
            });

            micButton.classList.add("is-listening");
            micButtonText.textContent = "Stop Microphone";
            micStatus.textContent =
                "Microphone is on! Speech recognition comes next.";

        } catch (error) {
            micStatus.textContent =
                "Please allow microphone access to continue.";
        }
    });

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
