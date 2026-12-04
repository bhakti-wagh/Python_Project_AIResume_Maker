document.addEventListener("DOMContentLoaded", () => {
  const menuButton = document.querySelector(".menu-toggle");
  const navigation = document.querySelector(".main-nav");
  if (menuButton && navigation) {
    menuButton.addEventListener("click", () => {
      const expanded = menuButton.getAttribute("aria-expanded") === "true";
      menuButton.setAttribute("aria-expanded", String(!expanded));
      navigation.classList.toggle("nav-open", !expanded);
    });
  }

  document.querySelectorAll(".alert-close").forEach((button) => {
    button.addEventListener("click", () => button.closest(".alert").remove());
  });

  const fileInput = document.querySelector("#resume-file");
  const fileName = document.querySelector("[data-file-name]");
  if (fileInput && fileName) {
    fileInput.addEventListener("change", () => {
      fileName.textContent = fileInput.files.length ? fileInput.files[0].name : "Choose a resume to upload";
    });
  }

  document.querySelectorAll("[data-upload-form]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      const file = form.querySelector('input[type="file"]').files[0];
      if (file && file.size > 5 * 1024 * 1024) {
        event.preventDefault();
        window.alert("Please choose a file smaller than 5 MB.");
      }
    });
  });

  document.querySelectorAll("[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  const coach = document.querySelector("[data-coach-widget]");
  if (coach) {
    const panel = coach.querySelector("[data-coach-panel]");
    const messageList = coach.querySelector("[data-coach-messages]");
    const form = coach.querySelector("[data-coach-form]");
    const question = form.querySelector('[name="question"]');
    const sendButton = form.querySelector("[data-coach-send]");
    const setOpen = (open) => {
      panel.hidden = !open;
      coach.querySelectorAll("[data-coach-toggle]").forEach((button) => {
        button.setAttribute("aria-expanded", String(open));
      });
      if (open) question.focus();
    };

    coach.querySelectorAll("[data-coach-toggle]").forEach((button) => {
      button.addEventListener("click", () => setOpen(panel.hidden));
    });
    coach.querySelectorAll("[data-coach-open]").forEach((button) => {
      button.addEventListener("click", () => {
        setOpen(true);
        const navigation = document.querySelector(".main-nav");
        const menuButton = document.querySelector(".menu-toggle");
        if (navigation) navigation.classList.remove("nav-open");
        if (menuButton) menuButton.setAttribute("aria-expanded", "false");
      });
    });

    const addMessage = (text, kind) => {
      const message = document.createElement("div");
      message.className = "coach-message " + kind;
      message.textContent = text;
      messageList.appendChild(message);
      messageList.scrollTop = messageList.scrollHeight;
      return message;
    };

    coach.querySelectorAll("[data-coach-prompt]").forEach((button) => {
      button.addEventListener("click", () => {
        question.value = button.dataset.coachPrompt;
        form.requestSubmit();
      });
    });

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const text = question.value.trim();
      if (!text || sendButton.disabled) return;
      addMessage(text, "coach-question");
      const requestBody = new URLSearchParams(new FormData(form));
      question.value = "";
      sendButton.disabled = true;
      sendButton.textContent = "…";
      const reply = addMessage("Looking at your saved career profile…", "coach-reply coach-pending");
      try {
        const response = await fetch(coach.dataset.endpoint, {
          method: "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8" },
          body: requestBody,
        });
        let data;
        try {
          data = await response.json();
        } catch (_error) {
          throw new Error("Your session may have expired. Refresh the page and try again.");
        }
        if (!response.ok) throw new Error(data.error || "I couldn't answer that just now. Please try again.");
        reply.textContent = data.answer;
        reply.classList.remove("coach-pending");
      } catch (error) {
        reply.textContent = error.message || "Connection issue. Please try again.";
        reply.classList.remove("coach-pending");
        reply.classList.add("coach-error");
      } finally {
        sendButton.disabled = false;
        sendButton.textContent = "↑";
        messageList.scrollTop = messageList.scrollHeight;
      }
    });
  }
});
