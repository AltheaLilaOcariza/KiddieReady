
document.addEventListener("DOMContentLoaded", function () {
    const body = document.body;
    const preview = document.getElementById("settings-preview");
    const volumeSlider = document.getElementById("volume-slider");
    const volumeValue = document.getElementById("volume-value");

    const themeInputs = document.querySelectorAll('input[name="theme"]');
    const darkModeInput = document.querySelector('input[name="dark_mode"]');
    const fontInputs = document.querySelectorAll('input[name="font_family"]');
    const sizeInputs = document.querySelectorAll('input[name="font_size"]');

    // THEME PREVIEW
    themeInputs.forEach(input => {
        input.addEventListener("change", function () {
            body.dataset.theme = this.value;
        });
    });

    // DARK MODE PREVIEW
    darkModeInput.addEventListener("change", function () {
        body.dataset.darkMode = this.checked ? "true" : "false";
    });

    // FONT FAMILY PREVIEW
    const fonts = {
        "poppins": "'Poppins', sans-serif",
        "comic-sans": "'Comic Sans MS', cursive",
        "arial": "Arial, sans-serif"
    };

    fontInputs.forEach(input => {
        input.addEventListener("change", function () {
            preview.style.fontFamily = fonts[this.value];
        });
    });

    // FONT SIZE PREVIEW
    const sizes = {
        "small": "13px",
        "medium": "16px",
        "large": "21px"
    };

    // APPLY SAVED FONT ON PAGE LOAD
    const selectedFont = document.querySelector(
        'input[name="font_family"]:checked'
    );

    if (selectedFont) {
        preview.style.fontFamily = fonts[selectedFont.value];
    }

    // APPLY SAVED FONT SIZE ON PAGE LOAD
    const selectedSize = document.querySelector(
        'input[name="font_size"]:checked'
    );

    if (selectedSize) {
        preview.style.fontSize = sizes[selectedSize.value];
    }

    sizeInputs.forEach(input => {
        input.addEventListener("change", function () {
            preview.style.fontSize = sizes[this.value];
        });
    });

    // VOLUME DISPLAY
    if (volumeSlider && volumeValue) {
        volumeValue.textContent = volumeSlider.value + "%";

        volumeSlider.addEventListener("input", function () {
            volumeValue.textContent = this.value + "%";
        });
    }
});
