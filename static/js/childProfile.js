
function openChildPinModal(button) {
    const modal = document.getElementById("childPinModal");
    const form = document.getElementById("childPinForm");
    const input = document.getElementById("childPinInput");

    form.action = button.dataset.selectUrl;
    input.value = "";

    modal.showModal();
    input.focus();
}

function closeChildPinModal() {
    document.getElementById("childPinModal").close();
}

function openParentPinModal(event) {
    event.preventDefault();

    const modal = document.getElementById("parentPinModal");
    const input = document.getElementById("parentPinInput");

    input.value = "";

    modal.showModal();
    input.focus();
}

function closeParentPinModal() {
    document.getElementById("parentPinModal").close();
}
