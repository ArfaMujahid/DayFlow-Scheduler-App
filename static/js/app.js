(() => {
  const backdrop = document.getElementById("errorModalBackdrop");
  const messageEl = document.getElementById("errorModalMessage");
  const closeButtons = document.querySelectorAll("[data-modal-close]");

  const showModal = (message) => {
    if (!backdrop || !messageEl) return;
    messageEl.textContent = message || "Something went wrong. Please try again.";
    backdrop.classList.add("active");
  };

  const hideModal = () => {
    if (!backdrop) return;
    backdrop.classList.remove("active");
  };

  if (backdrop) {
    backdrop.addEventListener("click", (event) => {
      if (event.target === backdrop) {
        hideModal();
      }
    });
  }

  closeButtons.forEach((btn) => btn.addEventListener("click", hideModal));

  // Show modal for any server-side error messages.
  const errorMessage = document.querySelector(".message.error");
  if (errorMessage) {
    showModal(errorMessage.textContent.trim());
  } else {
    const errorListItem = document.querySelector(".errorlist li");
    if (errorListItem) {
      showModal(errorListItem.textContent.trim());
    }
  }

  // Expose for API errors in JS.
  window.showErrorModal = showModal;

  // Theme handling: persist choice locally and resolve system theme.
  const body = document.body;
  const themeStorageKey = "timetune-theme";
  const storedTheme = window.localStorage?.getItem(themeStorageKey);
  const applySystemTheme = () => {
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    body.dataset.theme = prefersDark ? "dark" : "light";
  };

  if (body?.dataset?.theme) {
    if (body.dataset.theme === "system") {
      if (storedTheme && storedTheme !== "system") {
        body.dataset.theme = storedTheme;
      } else {
        applySystemTheme();
      }
    } else {
      window.localStorage?.setItem(themeStorageKey, body.dataset.theme);
    }
  }

  const themeSelect = document.querySelector("select[name='theme']");
  if (themeSelect && body) {
    themeSelect.addEventListener("change", (event) => {
      const value = event.target.value;
      window.localStorage?.setItem(themeStorageKey, value);
      if (value === "system") {
        applySystemTheme();
      } else {
        body.dataset.theme = value;
      }
    });
  }

  // Intercept fetch to surface API errors in the modal.
  const originalFetch = window.fetch;
  window.fetch = async (...args) => {
    const response = await originalFetch(...args);
    if (!response.ok) {
      let message = `Request failed (${response.status})`;
      try {
        const clone = response.clone();
        const contentType = clone.headers.get("content-type") || "";
        if (contentType.includes("application/json")) {
          const data = await clone.json();
          message = data.error || data.detail || data.message || message;
        } else {
          const text = await clone.text();
          if (text) {
            message = text;
          }
        }
      } catch {
        // ignore parsing failures
      }
      showModal(message);
    }
    return response;
  };

  // Confirm delete modal for app pages.
  const deleteBackdrop = document.getElementById("confirmDeleteBackdrop");
  const deleteForm = document.getElementById("confirmDeleteForm");
  const deleteMessage = document.getElementById("confirmDeleteMessage");
  const deleteClose = document.querySelector("[data-confirm-delete-close]");
  const deleteButtons = document.querySelectorAll("[data-confirm-delete]");

  if (deleteBackdrop && deleteForm && deleteMessage && deleteClose && deleteButtons.length) {
    const openDelete = (button) => {
      const action = button.getAttribute("data-delete-url");
      const message = button.getAttribute("data-delete-message");
      if (action) {
        deleteForm.setAttribute("action", action);
      }
      if (message) {
        deleteMessage.textContent = message;
      } else {
        deleteMessage.textContent = "Are you sure you want to delete this item?";
      }
      deleteBackdrop.classList.add("active");
    };

    const closeDelete = () => deleteBackdrop.classList.remove("active");

    deleteButtons.forEach((button) => {
      button.addEventListener("click", () => openDelete(button));
    });

    deleteClose.addEventListener("click", closeDelete);
    deleteBackdrop.addEventListener("click", (event) => {
      if (event.target === deleteBackdrop) {
        closeDelete();
      }
    });
  }
})();
