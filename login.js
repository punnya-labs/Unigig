document.addEventListener("DOMContentLoaded", () => {
  const loginForm = document.getElementById("loginForm");
  const emailInput = document.getElementById("email");
  const passwordInput = document.getElementById("password");
  const togglePasswordBtn = document.getElementById("togglePassword");
  const eyeIcon = document.getElementById("eyeIcon");
  const eyeOffIcon = document.getElementById("eyeOffIcon");
  const togglePasswordText = document.getElementById("togglePasswordText");

  const userTypeInputs = document.querySelectorAll('input[name="userType"]');
  const roleSubtitle = document.getElementById("roleSubtitle");
  const statusBanner = document.getElementById("statusBanner");
  const loginButton = document.getElementById("loginButton");
  const loginBtnText = loginButton.querySelector(".btn-text");
  const loginBtnSpinner = loginButton.querySelector(".btn-spinner");

  const userTypeError = document.getElementById("userTypeError");
  const emailError = document.getElementById("emailError");
  const passwordError = document.getElementById("passwordError");

  const forgotPasswordLink = document.getElementById("forgotPasswordLink");
  const signupLink = document.getElementById("signupLink");

  const forgotModal = document.getElementById("forgotModal");
  const closeForgotModal = document.getElementById("closeForgotModal");
  const cancelForgotBtn = document.getElementById("cancelForgotBtn");
  const forgotForm = document.getElementById("forgotForm");
  const resetEmailInput = document.getElementById("resetEmail");
  const resetEmailError = document.getElementById("resetEmailError");

  const ROLE_COPY = {
    "Job Seeker": {
      subtitle: "Sign in to your Job Seeker account to explore part-time roles.",
      emailPlaceholder: "seeker@example.com",
    },
    Company: {
      subtitle: "Sign in to your Company account to manage listings & applicants.",
      emailPlaceholder: "hr@company.com",
    },
    Admin: {
      subtitle: "Sign in to the Admin portal to oversee Unigig operations.",
      emailPlaceholder: "admin@unigig.com",
    },
  };

  function getSelectedUserType() {
    const selected = document.querySelector('input[name="userType"]:checked');
    return selected ? selected.value : "";
  }

  function isValidEmail(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value.trim());
  }

  function setFieldError(inputEl, errorEl, message) {
    errorEl.textContent = message;
    if (inputEl) {
      inputEl.setAttribute("aria-invalid", message ? "true" : "false");
    }
  }

  function showStatus(message, variant = "info") {
    statusBanner.textContent = message;
    statusBanner.className = `status-banner status-banner--${variant}`;
    statusBanner.hidden = false;
  }

  function clearStatus() {
    statusBanner.hidden = true;
    statusBanner.textContent = "";
    statusBanner.className = "status-banner";
  }

  function updateRoleContext() {
    const role = getSelectedUserType();
    const config = ROLE_COPY[role];
    if (!config) return;

    roleSubtitle.textContent = config.subtitle;
    emailInput.placeholder = config.emailPlaceholder;
    setFieldError(null, userTypeError, "");
  }

  function setLoadingState(isLoading) {
    loginButton.disabled = isLoading;
    loginBtnSpinner.hidden = !isLoading;
    loginBtnText.textContent = isLoading ? "Signing in..." : "Login";
  }

  // Update contextual text when switching User Type
  userTypeInputs.forEach((input) => {
    input.addEventListener("change", () => {
      updateRoleContext();
      clearStatus();
    });
  });

  // Show / Hide Password toggle
  togglePasswordBtn.addEventListener("click", () => {
    const isHidden = passwordInput.type === "password";
    passwordInput.type = isHidden ? "text" : "password";

    eyeIcon.hidden = isHidden;
    eyeOffIcon.hidden = !isHidden;

    const label = isHidden ? "Hide password" : "Show password";
    togglePasswordBtn.setAttribute("aria-label", label);
    togglePasswordBtn.setAttribute("title", label);
    togglePasswordBtn.setAttribute("aria-pressed", String(isHidden));
    togglePasswordText.textContent = isHidden ? "Hide" : "Show";
  });

  // Clear inline validation errors while typing
  emailInput.addEventListener("input", () => {
    if (emailError.textContent) {
      setFieldError(emailInput, emailError, "");
    }
    clearStatus();
  });

  passwordInput.addEventListener("input", () => {
    if (passwordError.textContent) {
      setFieldError(passwordInput, passwordError, "");
    }
    clearStatus();
  });

  // Validate and simulate frontend-only login submission
  loginForm.addEventListener("submit", (event) => {
    event.preventDefault();
    clearStatus();

    const userType = getSelectedUserType();
    const email = emailInput.value.trim();
    const password = passwordInput.value;

    let isValid = true;

    if (!userType) {
      setFieldError(null, userTypeError, "Please select a user type.");
      isValid = false;
    } else {
      setFieldError(null, userTypeError, "");
    }

    if (!email) {
      setFieldError(emailInput, emailError, "Email address is required.");
      isValid = false;
    } else if (!isValidEmail(email)) {
      setFieldError(emailInput, emailError, "Please enter a valid email address.");
      isValid = false;
    } else {
      setFieldError(emailInput, emailError, "");
    }

    if (!password) {
      setFieldError(passwordInput, passwordError, "Password is required.");
      isValid = false;
    } else if (password.length < 6) {
      setFieldError(passwordInput, passwordError, "Password must be at least 6 characters.");
      isValid = false;
    } else {
      setFieldError(passwordInput, passwordError, "");
    }

    if (!isValid) {
      showStatus("Please fix the highlighted fields before logging in.", "error");
      return;
    }

    setLoadingState(true);

    // Simulated frontend response (backend & MongoDB will be connected later)
    window.setTimeout(() => {
      setLoadingState(false);
      showStatus(
        `Login validated for ${userType} (${email}). Backend authentication will be connected next.`,
        "success"
      );
    }, 650);
  });

  // Forgot Password modal controls
  function openForgotModal() {
    resetEmailInput.value = emailInput.value.trim();
    setFieldError(resetEmailInput, resetEmailError, "");
    forgotModal.hidden = false;
    resetEmailInput.focus();
  }

  function closeModal() {
    forgotModal.hidden = true;
    forgotPasswordLink.focus();
  }

  forgotPasswordLink.addEventListener("click", (event) => {
    event.preventDefault();
    openForgotModal();
  });

  closeForgotModal.addEventListener("click", closeModal);
  cancelForgotBtn.addEventListener("click", closeModal);

  forgotModal.addEventListener("click", (event) => {
    if (event.target === forgotModal) {
      closeModal();
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !forgotModal.hidden) {
      closeModal();
    }
  });

  forgotForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const resetEmail = resetEmailInput.value.trim();

    if (!resetEmail) {
      setFieldError(resetEmailInput, resetEmailError, "Please enter your email address.");
      return;
    }

    if (!isValidEmail(resetEmail)) {
      setFieldError(resetEmailInput, resetEmailError, "Please enter a valid email address.");
      return;
    }

    setFieldError(resetEmailInput, resetEmailError, "");
    closeModal();
    showStatus(
      `Password reset preview triggered for ${resetEmail}. Connect backend to send emails.`,
      "info"
    );
  });

  // Graceful Sign Up link notice while standalone frontend is built first
  signupLink.addEventListener("click", (event) => {
    event.preventDefault();
    showStatus(
      "Sign Up page is not created yet — link it to signup.html when ready.",
      "info"
    );
  });

  updateRoleContext();
});
