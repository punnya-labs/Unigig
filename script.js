document.addEventListener("DOMContentLoaded", () => {
  // Navigation & Views
  const navHomeLink = document.getElementById("navHomeLink");
  const navBrandLink = document.getElementById("navBrandLink");
  const navLoginBtn = document.getElementById("navLoginBtn");
  const navSignupBtn = document.getElementById("navSignupBtn");
  const tabLogin = document.getElementById("tabLogin");
  const tabSignup = document.getElementById("tabSignup");
  const loginView = document.getElementById("loginView");
  const signupView = document.getElementById("signupView");
  const goToSignupLink = document.getElementById("goToSignupLink");
  const goToLoginLink = document.getElementById("goToLoginLink");
  const statusBanner = document.getElementById("statusBanner");

  // Brand Panel Dynamic Copy
  const brandHeadline = document.getElementById("brandHeadline");
  const brandDescription = document.getElementById("brandDescription");

  // Login Elements
  const loginForm = document.getElementById("loginForm");
  const loginSubtitle = document.getElementById("loginSubtitle");
  const loginEmail = document.getElementById("loginEmail");
  const loginPassword = document.getElementById("loginPassword");
  const loginSubmitBtn = document.getElementById("loginSubmitBtn");
  const adminNotice = document.getElementById("adminNotice");
  const loginSignupPrompt = document.getElementById("loginSignupPrompt");
  const loginRoleInputs = document.querySelectorAll('input[name="loginUserType"]');

  // Sign Up Elements
  const signupSubtitle = document.getElementById("signupSubtitle");
  const signupRoleInputs = document.querySelectorAll('input[name="signupUserType"]');
  const jobSeekerForm = document.getElementById("jobSeekerForm");
  const companyForm = document.getElementById("companyForm");

  // Job Seeker Registration Fields
  const jsFullName = document.getElementById("jsFullName");
  const jsEmail = document.getElementById("jsEmail");
  const jsPhone = document.getElementById("jsPhone");
  const jsPassword = document.getElementById("jsPassword");
  const jsConfirmPassword = document.getElementById("jsConfirmPassword");
  const jsResume = document.getElementById("jsResume");
  const jsSubmitBtn = document.getElementById("jsSubmitBtn");

  // Company Registration Fields
  const coName = document.getElementById("coName");
  const coEmail = document.getElementById("coEmail");
  const coPhone = document.getElementById("coPhone");
  const coAddress = document.getElementById("coAddress");
  const coDocument = document.getElementById("coDocument");
  const coPassword = document.getElementById("coPassword");
  const coConfirmPassword = document.getElementById("coConfirmPassword");
  const coSubmitBtn = document.getElementById("coSubmitBtn");

  // Forgot Password Modal
  const forgotPasswordLink = document.getElementById("forgotPasswordLink");
  const forgotModal = document.getElementById("forgotModal");
  const closeForgotModal = document.getElementById("closeForgotModal");
  const cancelForgotBtn = document.getElementById("cancelForgotBtn");
  const forgotForm = document.getElementById("forgotForm");
  const resetEmail = document.getElementById("resetEmail");

  const MAX_FILE_BYTES = 5 * 1024 * 1024;
  const ALLOWED_RESUME_EXTS = ["pdf", "doc", "docx"];
  const ALLOWED_DOC_EXTS = ["pdf", "jpg", "jpeg", "png", "doc", "docx"];

  const LOGIN_ROLE_CONFIG = {
    "Job Seeker": {
      subtitle: "Sign in as a Job Seeker to explore part-time roles.",
      placeholder: "seeker@example.com",
      isAdmin: false,
    },
    Company: {
      subtitle: "Sign in to your Company account to manage jobs and applicants.",
      placeholder: "hr@company.com",
      isAdmin: false,
    },
    Admin: {
      subtitle: "Separate Admin Portal — sign in with administrator credentials.",
      placeholder: "admin@unigig.com",
      isAdmin: true,
    },
  };

  // ---------- Helpers ----------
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

  function setFieldError(inputEl, errorId, message) {
    const errorEl = document.getElementById(errorId);
    if (errorEl) {
      errorEl.textContent = message;
    }
    if (inputEl) {
      inputEl.setAttribute("aria-invalid", message ? "true" : "false");
    }
  }

  function setFileError(boxId, errorId, message) {
    const box = document.getElementById(boxId);
    const errorEl = document.getElementById(errorId);
    if (errorEl) {
      errorEl.textContent = message;
    }
    if (box) {
      box.classList.toggle("is-invalid", Boolean(message));
    }
  }

  function setButtonLoading(button, isLoading, defaultLabel, loadingLabel) {
    const textEl = button.querySelector(".btn-text");
    const spinnerEl = button.querySelector(".btn-spinner");
    button.disabled = isLoading;
    if (spinnerEl) spinnerEl.hidden = !isLoading;
    if (textEl) textEl.textContent = isLoading ? loadingLabel : defaultLabel;
  }

  function isValidEmail(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value.trim());
  }

  function isValidPhone(value) {
    const digits = value.replace(/\D/g, "");
    return digits.length >= 7 && digits.length <= 15;
  }

  function formatFileSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  function validateFileInput(inputEl, boxId, errorId, allowedExts, requiredMessage) {
    const file = inputEl.files && inputEl.files[0];
    if (!file) {
      setFileError(boxId, errorId, requiredMessage);
      return false;
    }

    const ext = file.name.split(".").pop().toLowerCase();
    if (!allowedExts.includes(ext)) {
      setFileError(
        boxId,
        errorId,
        `Invalid file type. Allowed: ${allowedExts.map((item) => item.toUpperCase()).join(", ")}.`
      );
      return false;
    }

    if (file.size > MAX_FILE_BYTES) {
      setFileError(boxId, errorId, "File size must be 5 MB or smaller.");
      return false;
    }

    setFileError(boxId, errorId, "");
    return true;
  }

  function setupFilePicker({ inputEl, boxId, titleId, metaId, errorId, defaultTitle, defaultMeta, allowedExts }) {
    const box = document.getElementById(boxId);
    const titleEl = document.getElementById(titleId);
    const metaEl = document.getElementById(metaId);

    inputEl.addEventListener("change", () => {
      const file = inputEl.files && inputEl.files[0];
      if (!file) {
        box.classList.remove("has-file");
        titleEl.textContent = defaultTitle;
        metaEl.textContent = defaultMeta;
        return;
      }

      box.classList.add("has-file");
      titleEl.textContent = file.name;
      metaEl.textContent = `${formatFileSize(file.size)} selected`;
      validateFileInput(inputEl, boxId, errorId, allowedExts, "Please select a valid file.");
      clearStatus();
    });
  }

  // ---------- View Switching (Login <-> Sign Up) ----------
  function switchAuthView(viewName) {
    const showLogin = viewName === "login";

    loginView.hidden = !showLogin;
    signupView.hidden = showLogin;

    tabLogin.classList.toggle("is-active", showLogin);
    tabSignup.classList.toggle("is-active", !showLogin);
    tabLogin.setAttribute("aria-selected", String(showLogin));
    tabSignup.setAttribute("aria-selected", String(!showLogin));

    if (navLoginBtn && navSignupBtn) {
      navLoginBtn.classList.toggle("is-active", showLogin);
      navSignupBtn.classList.toggle("is-active", !showLogin);
    }

    if (showLogin) {
      brandHeadline.textContent = "Find flexible part-time work around your schedule.";
      brandDescription.textContent =
        "A trusted recruitment platform connecting students and part-time professionals with verified local and remote companies.";
    } else {
      brandHeadline.textContent = "Join UniGig as a Job Seeker or Hiring Company.";
      brandDescription.textContent =
        "Create your account in minutes to apply for part-time gigs or publish verified job opportunities.";
    }

    clearStatus();
  }

  if (navHomeLink) {
    navHomeLink.addEventListener("click", () => switchAuthView("login"));
  }
  if (navBrandLink) {
    navBrandLink.addEventListener("click", () => switchAuthView("login"));
  }
  if (navLoginBtn) {
    navLoginBtn.addEventListener("click", () => switchAuthView("login"));
  }
  if (navSignupBtn) {
    navSignupBtn.addEventListener("click", () => switchAuthView("signup"));
  }
  tabLogin.addEventListener("click", () => switchAuthView("login"));
  tabSignup.addEventListener("click", () => switchAuthView("signup"));
  goToSignupLink.addEventListener("click", () => switchAuthView("signup"));
  goToLoginLink.addEventListener("click", () => switchAuthView("login"));

  // ---------- Login User Type Context ----------
  function getSelectedRadioValue(name) {
    const checked = document.querySelector(`input[name="${name}"]:checked`);
    return checked ? checked.value : "";
  }

  function updateLoginRoleContext() {
    const role = getSelectedRadioValue("loginUserType");
    const config = LOGIN_ROLE_CONFIG[role];
    if (!config) return;

    loginSubtitle.textContent = config.subtitle;
    loginEmail.placeholder = config.placeholder;
    adminNotice.hidden = !config.isAdmin;
    loginSignupPrompt.hidden = config.isAdmin;
    setFieldError(null, "loginUserTypeError", "");
  }

  loginRoleInputs.forEach((radio) => {
    radio.addEventListener("change", () => {
      updateLoginRoleContext();
      clearStatus();
    });
  });

  // ---------- Sign Up User Type Switch (Job Seeker vs Company) ----------
  function updateSignupRoleContext() {
    const role = getSelectedRadioValue("signupUserType");
    const isJobSeeker = role === "Job Seeker";

    jobSeekerForm.hidden = !isJobSeeker;
    companyForm.hidden = isJobSeeker;
    signupSubtitle.textContent = isJobSeeker
      ? "Register as a Job Seeker and upload your resume."
      : "Register your Company to post verified part-time jobs.";
    clearStatus();
  }

  signupRoleInputs.forEach((radio) => {
    radio.addEventListener("change", updateSignupRoleContext);
  });

  // ---------- Unified Show / Hide Password Toggle ----------
  document.querySelectorAll(".password-toggle").forEach((toggleBtn) => {
    toggleBtn.addEventListener("click", () => {
      const targetId = toggleBtn.getAttribute("data-target");
      const targetInput = document.getElementById(targetId);
      if (!targetInput) return;

      const isHidden = targetInput.type === "password";
      targetInput.type = isHidden ? "text" : "password";

      const eyeIcon = toggleBtn.querySelector(".icon-eye");
      const eyeOffIcon = toggleBtn.querySelector(".icon-eye-off");
      if (eyeIcon) eyeIcon.hidden = isHidden;
      if (eyeOffIcon) eyeOffIcon.hidden = !isHidden;

      const label = isHidden ? "Hide password" : "Show password";
      toggleBtn.setAttribute("aria-label", label);
      toggleBtn.setAttribute("title", label);
      toggleBtn.setAttribute("aria-pressed", String(isHidden));
    });
  });

  // ---------- Live Error Clearing & Password Match Helpers ----------
  function attachClearOnInput(pairs) {
    pairs.forEach(([inputEl, errorId]) => {
      inputEl.addEventListener("input", () => {
        setFieldError(inputEl, errorId, "");
        clearStatus();
      });
    });
  }

  function attachPasswordMatchCheck(passEl, confirmEl, confirmErrorId) {
    function checkMatch() {
      const pass = passEl.value;
      const confirm = confirmEl.value;
      if (!confirm) {
        setFieldError(confirmEl, confirmErrorId, "");
        return;
      }
      if (pass !== confirm) {
        setFieldError(confirmEl, confirmErrorId, "Passwords do not match.");
      } else {
        setFieldError(confirmEl, confirmErrorId, "");
      }
    }

    passEl.addEventListener("input", checkMatch);
    confirmEl.addEventListener("input", checkMatch);
  }

  attachClearOnInput([
    [loginEmail, "loginEmailError"],
    [loginPassword, "loginPasswordError"],
    [jsFullName, "jsFullNameError"],
    [jsEmail, "jsEmailError"],
    [jsPhone, "jsPhoneError"],
    [jsPassword, "jsPasswordError"],
    [coName, "coNameError"],
    [coEmail, "coEmailError"],
    [coPhone, "coPhoneError"],
    [coAddress, "coAddressError"],
    [coPassword, "coPasswordError"],
    [resetEmail, "resetEmailError"],
  ]);

  attachPasswordMatchCheck(jsPassword, jsConfirmPassword, "jsConfirmPasswordError");
  attachPasswordMatchCheck(coPassword, coConfirmPassword, "coConfirmPasswordError");

  // Setup File Pickers
  setupFilePicker({
    inputEl: jsResume,
    boxId: "jsResumeBox",
    titleId: "jsResumeTitle",
    metaId: "jsResumeMeta",
    errorId: "jsResumeError",
    defaultTitle: "Click to upload your resume",
    defaultMeta: "PDF, DOC, or DOCX (Max 5 MB)",
    allowedExts: ALLOWED_RESUME_EXTS,
  });

  setupFilePicker({
    inputEl: coDocument,
    boxId: "coDocumentBox",
    titleId: "coDocumentTitle",
    metaId: "coDocumentMeta",
    errorId: "coDocumentError",
    defaultTitle: "Upload registration certificate or license",
    defaultMeta: "PDF, JPG, PNG, DOC, DOCX (Max 5 MB)",
    allowedExts: ALLOWED_DOC_EXTS,
  });

  // ---------- Login Validation & Submit ----------
  loginForm.addEventListener("submit", (event) => {
    event.preventDefault();
    clearStatus();

    const userType = getSelectedRadioValue("loginUserType");
    const email = loginEmail.value.trim();
    const password = loginPassword.value;
    let isValid = true;

    if (!userType) {
      setFieldError(null, "loginUserTypeError", "Please select a user type.");
      isValid = false;
    } else {
      setFieldError(null, "loginUserTypeError", "");
    }

    if (!email) {
      setFieldError(loginEmail, "loginEmailError", "Email address is required.");
      isValid = false;
    } else if (!isValidEmail(email)) {
      setFieldError(loginEmail, "loginEmailError", "Please enter a valid email address.");
      isValid = false;
    } else {
      setFieldError(loginEmail, "loginEmailError", "");
    }

    if (!password) {
      setFieldError(loginPassword, "loginPasswordError", "Password is required.");
      isValid = false;
    } else if (password.length < 6) {
      setFieldError(loginPassword, "loginPasswordError", "Password must be at least 6 characters.");
      isValid = false;
    } else {
      setFieldError(loginPassword, "loginPasswordError", "");
    }

    if (!isValid) {
      showStatus("Please fix the highlighted login fields.", "error");
      return;
    }

    setButtonLoading(loginSubmitBtn, true, "Login", "Signing in...");
    window.setTimeout(() => {
      setButtonLoading(loginSubmitBtn, false, "Login", "Signing in...");
      showStatus(
        `${userType} login validated for ${email}. Backend & MongoDB will be connected next.`,
        "success"
      );
    }, 650);
  });

  // ---------- Job Seeker Sign Up Validation & Submit ----------
  jobSeekerForm.addEventListener("submit", (event) => {
    event.preventDefault();
    clearStatus();

    const fullName = jsFullName.value.trim();
    const email = jsEmail.value.trim();
    const phone = jsPhone.value.trim();
    const password = jsPassword.value;
    const confirmPassword = jsConfirmPassword.value;
    let isValid = true;

    if (!fullName) {
      setFieldError(jsFullName, "jsFullNameError", "Full name is required.");
      isValid = false;
    } else if (fullName.length < 2) {
      setFieldError(jsFullName, "jsFullNameError", "Please enter your full name.");
      isValid = false;
    } else {
      setFieldError(jsFullName, "jsFullNameError", "");
    }

    if (!email) {
      setFieldError(jsEmail, "jsEmailError", "Email address is required.");
      isValid = false;
    } else if (!isValidEmail(email)) {
      setFieldError(jsEmail, "jsEmailError", "Please enter a valid email address.");
      isValid = false;
    } else {
      setFieldError(jsEmail, "jsEmailError", "");
    }

    if (!phone) {
      setFieldError(jsPhone, "jsPhoneError", "Phone number is required.");
      isValid = false;
    } else if (!isValidPhone(phone)) {
      setFieldError(jsPhone, "jsPhoneError", "Enter a valid phone number (7–15 digits).");
      isValid = false;
    } else {
      setFieldError(jsPhone, "jsPhoneError", "");
    }

    if (!password) {
      setFieldError(jsPassword, "jsPasswordError", "Password is required.");
      isValid = false;
    } else if (password.length < 6) {
      setFieldError(jsPassword, "jsPasswordError", "Password must be at least 6 characters.");
      isValid = false;
    } else {
      setFieldError(jsPassword, "jsPasswordError", "");
    }

    if (!confirmPassword) {
      setFieldError(jsConfirmPassword, "jsConfirmPasswordError", "Please confirm your password.");
      isValid = false;
    } else if (password !== confirmPassword) {
      setFieldError(jsConfirmPassword, "jsConfirmPasswordError", "Passwords do not match.");
      isValid = false;
    } else {
      setFieldError(jsConfirmPassword, "jsConfirmPasswordError", "");
    }

    const hasValidResume = validateFileInput(
      jsResume,
      "jsResumeBox",
      "jsResumeError",
      ALLOWED_RESUME_EXTS,
      "Please upload your resume."
    );
    if (!hasValidResume) {
      isValid = false;
    }

    if (!isValid) {
      showStatus("Please complete all required Job Seeker fields correctly.", "error");
      return;
    }

    const resumeName = jsResume.files[0].name;
    setButtonLoading(jsSubmitBtn, true, "Create Account", "Creating account...");
    window.setTimeout(() => {
      setButtonLoading(jsSubmitBtn, false, "Create Account", "Creating account...");
      showStatus(
        `Job Seeker account ready for ${fullName} (${email}) with resume "${resumeName}". Backend will be connected next.`,
        "success"
      );
    }, 650);
  });

  // ---------- Company Sign Up Validation & Submit ----------
  companyForm.addEventListener("submit", (event) => {
    event.preventDefault();
    clearStatus();

    const companyName = coName.value.trim();
    const companyEmail = coEmail.value.trim();
    const phone = coPhone.value.trim();
    const address = coAddress.value.trim();
    const password = coPassword.value;
    const confirmPassword = coConfirmPassword.value;
    let isValid = true;

    if (!companyName) {
      setFieldError(coName, "coNameError", "Company name is required.");
      isValid = false;
    } else {
      setFieldError(coName, "coNameError", "");
    }

    if (!companyEmail) {
      setFieldError(coEmail, "coEmailError", "Company email is required.");
      isValid = false;
    } else if (!isValidEmail(companyEmail)) {
      setFieldError(coEmail, "coEmailError", "Please enter a valid company email.");
      isValid = false;
    } else {
      setFieldError(coEmail, "coEmailError", "");
    }

    if (!phone) {
      setFieldError(coPhone, "coPhoneError", "Phone number is required.");
      isValid = false;
    } else if (!isValidPhone(phone)) {
      setFieldError(coPhone, "coPhoneError", "Enter a valid phone number (7–15 digits).");
      isValid = false;
    } else {
      setFieldError(coPhone, "coPhoneError", "");
    }

    if (!address) {
      setFieldError(coAddress, "coAddressError", "Company address is required.");
      isValid = false;
    } else {
      setFieldError(coAddress, "coAddressError", "");
    }

    const hasValidDoc = validateFileInput(
      coDocument,
      "coDocumentBox",
      "coDocumentError",
      ALLOWED_DOC_EXTS,
      "Please upload your company registration document."
    );
    if (!hasValidDoc) {
      isValid = false;
    }

    if (!password) {
      setFieldError(coPassword, "coPasswordError", "Password is required.");
      isValid = false;
    } else if (password.length < 6) {
      setFieldError(coPassword, "coPasswordError", "Password must be at least 6 characters.");
      isValid = false;
    } else {
      setFieldError(coPassword, "coPasswordError", "");
    }

    if (!confirmPassword) {
      setFieldError(coConfirmPassword, "coConfirmPasswordError", "Please confirm your password.");
      isValid = false;
    } else if (password !== confirmPassword) {
      setFieldError(coConfirmPassword, "coConfirmPasswordError", "Passwords do not match.");
      isValid = false;
    } else {
      setFieldError(coConfirmPassword, "coConfirmPasswordError", "");
    }

    if (!isValid) {
      showStatus("Please complete all required Company registration fields correctly.", "error");
      return;
    }

    const docName = coDocument.files[0].name;
    setButtonLoading(coSubmitBtn, true, "Register Company", "Registering...");
    window.setTimeout(() => {
      setButtonLoading(coSubmitBtn, false, "Register Company", "Registering...");
      showStatus(
        `Company registration validated for ${companyName} (${companyEmail}) with document "${docName}". Backend will be connected next.`,
        "success"
      );
    }, 650);
  });

  // ---------- Forgot Password Modal ----------
  function openForgotModal() {
    resetEmail.value = loginEmail.value.trim();
    setFieldError(resetEmail, "resetEmailError", "");
    forgotModal.hidden = false;
    resetEmail.focus();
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
    const email = resetEmail.value.trim();

    if (!email) {
      setFieldError(resetEmail, "resetEmailError", "Email address is required.");
      return;
    }
    if (!isValidEmail(email)) {
      setFieldError(resetEmail, "resetEmailError", "Please enter a valid email address.");
      return;
    }

    setFieldError(resetEmail, "resetEmailError", "");
    closeModal();
    showStatus(
      `Password reset preview sent for ${email}. Connect backend to deliver reset emails.`,
      "info"
    );
  });

  // Initialize default view contexts
  updateLoginRoleContext();
  updateSignupRoleContext();
});
