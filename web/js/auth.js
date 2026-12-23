document.addEventListener("DOMContentLoaded", () => {
  const statusBanner = document.getElementById("statusBanner");
  const mobileMenuToggle = document.getElementById("mobileMenuToggle");
  const primaryNav = document.getElementById("primaryNav");

  // Responsive Mobile Navigation Toggle
  if (mobileMenuToggle && primaryNav) {
    const iconMenu = mobileMenuToggle.querySelector(".icon-menu");
    const iconClose = mobileMenuToggle.querySelector(".icon-close");

    function setMenuOpen(isOpen) {
      primaryNav.classList.toggle("is-open", isOpen);
      mobileMenuToggle.setAttribute("aria-expanded", String(isOpen));
      if (iconMenu) iconMenu.hidden = isOpen;
      if (iconClose) iconClose.hidden = !isOpen;
    }

    mobileMenuToggle.addEventListener("click", () => {
      setMenuOpen(!primaryNav.classList.contains("is-open"));
    });

    primaryNav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => setMenuOpen(false));
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && primaryNav.classList.contains("is-open")) {
        setMenuOpen(false);
      }
    });
  }

  function showStatus(message, variant = "info") {
    if (!statusBanner) return;
    statusBanner.textContent = message;
    statusBanner.className = `status-banner status-banner--${variant}`;
    statusBanner.hidden = false;
  }

  function clearStatus() {
    if (!statusBanner) return;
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

  function setButtonLoading(button, isLoading, defaultLabel, loadingLabel) {
    const textEl = button.querySelector(".btn-text");
    const spinnerEl = button.querySelector(".btn-spinner");
    button.disabled = isLoading;
    if (spinnerEl) spinnerEl.hidden = !isLoading;
    if (textEl) textEl.textContent = isLoading ? loadingLabel : defaultLabel;
  }

  function getCookie(name) {
    const match = document.cookie.match(new RegExp("(^|; )" + name + "=([^;]*)"));
    return match ? decodeURIComponent(match[2]) : "";
  }

  function isValidEmail(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value.trim());
  }

  function isValidPhone(value) {
    const digits = value.replace(/\D/g, "");
    return digits.length >= 7 && digits.length <= 15;
  }

  function attachClearOnInput(pairs) {
    pairs.forEach(([inputEl, errorId]) => {
      if (!inputEl) return;
      inputEl.addEventListener("input", () => {
        setFieldError(inputEl, errorId, "");
        clearStatus();
      });
    });
  }

  function attachPasswordMatchCheck(passEl, confirmEl, confirmErrorId) {
    if (!passEl || !confirmEl) return;

    function checkMatch() {
      if (!confirmEl.value) {
        setFieldError(confirmEl, confirmErrorId, "");
        return;
      }
      if (passEl.value !== confirmEl.value) {
        setFieldError(confirmEl, confirmErrorId, "Passwords do not match.");
      } else {
        setFieldError(confirmEl, confirmErrorId, "");
      }
    }

    passEl.addEventListener("input", checkMatch);
    confirmEl.addEventListener("input", checkMatch);
  }

  // Unified Show / Hide Password toggle across both pages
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

  // ==================== LOGIN PAGE LOGIC ====================
  const loginForm = document.getElementById("loginForm");
  if (loginForm) {
    const loginEmail = document.getElementById("loginEmail");
    const loginPassword = document.getElementById("loginPassword");
    const loginSubmitBtn = document.getElementById("loginSubmitBtn");
    const continueEmailBtn = document.getElementById("continueEmailBtn");
    const continueAppleBtn = document.getElementById("continueAppleBtn");

    const forgotPasswordLink = document.getElementById("forgotPasswordLink");
    const forgotModal = document.getElementById("forgotModal");
    const closeForgotModal = document.getElementById("closeForgotModal");
    const cancelForgotBtn = document.getElementById("cancelForgotBtn");
    const forgotForm = document.getElementById("forgotForm");
    const resetEmail = document.getElementById("resetEmail");

    attachClearOnInput([
      [loginEmail, "loginEmailError"],
      [loginPassword, "loginPasswordError"],
      [resetEmail, "resetEmailError"],
    ]);

    if (continueEmailBtn) {
      continueEmailBtn.addEventListener("click", () => {
        clearStatus();
        loginEmail.focus();
        loginEmail.classList.add("is-highlighted");
        window.setTimeout(() => {
          loginEmail.classList.remove("is-highlighted");
        }, 1200);
        showStatus("Enter your email address and password below to sign in.", "info");
      });
    }

    if (continueAppleBtn) {
      continueAppleBtn.addEventListener("click", () => {
        clearStatus();
        showStatus(
          "Continue with Apple (iOS) requires Sign in with Apple OAuth configured on the backend.",
          "info"
        );
      });
    }

    // Ensure CSRF cookie is issued for Django session authentication
    fetch("/api/auth/csrf/", { credentials: "include" }).catch(() => {});

    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      clearStatus();

      const identifier = loginEmail.value.trim();
      const password = loginPassword.value;
      let isValid = true;

      if (!identifier) {
        setFieldError(loginEmail, "loginEmailError", "Email address or username is required.");
        isValid = false;
      } else if (identifier.includes("@") && !isValidEmail(identifier)) {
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
        showStatus("Please fix the highlighted fields to log in.", "error");
        return;
      }

      setButtonLoading(loginSubmitBtn, true, "Login", "Signing in...");
      try {
        if (!getCookie("csrftoken")) {
          await fetch("/api/auth/csrf/", { credentials: "include" });
        }
        const response = await fetch("/api/auth/login/", {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": getCookie("csrftoken"),
          },
          body: JSON.stringify({ identifier, password }),
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
          throw new Error(data.detail || "Unable to sign in. Please check your credentials.");
        }
        showStatus("Login successful! Redirecting...", "success");
        window.location.href = data.redirect || "/";
      } catch (err) {
        setButtonLoading(loginSubmitBtn, false, "Login", "Signing in...");
        showStatus(err.message || "Unable to connect to authentication server.", "error");
      }
    });

    // Forgot Password Modal
    if (forgotPasswordLink && forgotModal) {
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
          `Input validated for ${email}. Backend email delivery is required to send a password reset link.`,
          "info"
        );
      });
    }
  }

  // ==================== SIGN UP PAGE LOGIC ====================
  const signupRoleInputs = document.querySelectorAll('input[name="signupAccountType"]');
  const jobSeekerForm = document.getElementById("jobSeekerForm");
  const companyForm = document.getElementById("companyForm");
  const signupSubtitle = document.getElementById("signupSubtitle");

  if (jobSeekerForm && companyForm) {
    const jsFullName = document.getElementById("jsFullName");
    const jsEmail = document.getElementById("jsEmail");
    const jsPhone = document.getElementById("jsPhone");
    const jsPassword = document.getElementById("jsPassword");
    const jsConfirmPassword = document.getElementById("jsConfirmPassword");
    const jsSubmitBtn = document.getElementById("jsSubmitBtn");

    const coName = document.getElementById("coName");
    const coEmail = document.getElementById("coEmail");
    const coPhone = document.getElementById("coPhone");
    const coAddress = document.getElementById("coAddress");
    const coDocuments = document.getElementById("coDocuments");
    const coDocsList = document.getElementById("coDocsList");
    const coPassword = document.getElementById("coPassword");
    const coConfirmPassword = document.getElementById("coConfirmPassword");
    const coSubmitBtn = document.getElementById("coSubmitBtn");

    let selectedCompanyFiles = [];
    const ALLOWED_EXT = [".pdf", ".jpg", ".jpeg", ".png"];
    const MAX_FILES = 5;
    const MAX_SIZE = 5 * 1024 * 1024;

    function formatSize(bytes) {
      if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
      return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
    }

    function renderCompanyFiles() {
      if (!coDocsList) return;
      coDocsList.innerHTML = "";
      selectedCompanyFiles.forEach((file, index) => {
        const li = document.createElement("li");
        li.className = "file-item";

        const nameSpan = document.createElement("span");
        nameSpan.className = "file-item-name";
        nameSpan.textContent = file.name;

        const sizeSpan = document.createElement("span");
        sizeSpan.className = "file-item-size";
        sizeSpan.textContent = formatSize(file.size);

        const removeBtn = document.createElement("button");
        removeBtn.type = "button";
        removeBtn.className = "file-remove-btn";
        removeBtn.setAttribute("aria-label", `Remove ${file.name}`);
        removeBtn.textContent = "×";
        removeBtn.addEventListener("click", () => {
          selectedCompanyFiles.splice(index, 1);
          renderCompanyFiles();
          setFieldError(coDocuments, "coDocumentsError", "");
        });

        li.appendChild(nameSpan);
        li.appendChild(sizeSpan);
        li.appendChild(removeBtn);
        coDocsList.appendChild(li);
      });
    }

    if (coDocuments) {
      coDocuments.addEventListener("change", () => {
        const incoming = Array.from(coDocuments.files || []);
        let errorMsg = "";

        for (const file of incoming) {
          const dotIdx = file.name.lastIndexOf(".");
          const ext = dotIdx >= 0 ? file.name.slice(dotIdx).toLowerCase() : "";
          if (!ALLOWED_EXT.includes(ext)) {
            errorMsg = `'${file.name}' is not allowed. Use PDF, JPG, JPEG, or PNG.`;
            continue;
          }
          if (file.size > MAX_SIZE) {
            errorMsg = `'${file.name}' exceeds the 5 MB size limit.`;
            continue;
          }
          const isDuplicate = selectedCompanyFiles.some(
            (existing) => existing.name === file.name && existing.size === file.size
          );
          if (isDuplicate) continue;
          if (selectedCompanyFiles.length >= MAX_FILES) {
            errorMsg = `Maximum ${MAX_FILES} documents allowed.`;
            break;
          }
          selectedCompanyFiles.push(file);
        }

        coDocuments.value = "";
        renderCompanyFiles();
        setFieldError(coDocuments, "coDocumentsError", errorMsg);
      });
    }

    function updateSignupType() {
      const checked = document.querySelector('input[name="signupAccountType"]:checked');
      const isJobSeeker = !checked || checked.value === "Job Seeker";

      jobSeekerForm.hidden = !isJobSeeker;
      companyForm.hidden = isJobSeeker;

      if (signupSubtitle) {
        signupSubtitle.textContent = isJobSeeker
          ? "Choose your account type and create your account as a Job Seeker."
          : "Choose your account type and create your account as a Company.";
      }
      clearStatus();
    }

    signupRoleInputs.forEach((input) => {
      input.addEventListener("change", updateSignupType);
    });

    attachClearOnInput([
      [jsFullName, "jsFullNameError"],
      [jsEmail, "jsEmailError"],
      [jsPhone, "jsPhoneError"],
      [jsPassword, "jsPasswordError"],
      [coName, "coNameError"],
      [coEmail, "coEmailError"],
      [coPhone, "coPhoneError"],
      [coAddress, "coAddressError"],
      [coPassword, "coPasswordError"],
    ]);

    attachPasswordMatchCheck(jsPassword, jsConfirmPassword, "jsConfirmPasswordError");
    attachPasswordMatchCheck(coPassword, coConfirmPassword, "coConfirmPasswordError");

    // Ensure CSRF cookie is issued for registration calls
    fetch("/api/auth/csrf/", { credentials: "include" }).catch(() => {});

    async function submitRegistration(payload, button, defaultLabel, files = []) {
      setButtonLoading(button, true, defaultLabel, "Creating account...");
      try {
        if (!getCookie("csrftoken")) {
          await fetch("/api/auth/csrf/", { credentials: "include" });
        }
        let body;
        const headers = { "X-CSRFToken": getCookie("csrftoken") };
        if (files.length > 0) {
          const formData = new FormData();
          Object.entries(payload).forEach(([k, v]) => formData.append(k, v));
          files.forEach((f) => formData.append("documents", f));
          body = formData;
        } else {
          headers["Content-Type"] = "application/json";
          body = JSON.stringify(payload);
        }
        const response = await fetch("/api/auth/register/", {
          method: "POST",
          credentials: "include",
          headers,
          body,
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
          throw new Error(data.detail || "Unable to create account. Please check your details.");
        }
        showStatus(
          data.message || "Account created! Queued for admin verification. Redirecting to login...",
          "success"
        );
        window.setTimeout(() => {
          window.location.href = "/login.html";
        }, 1200);
      } catch (err) {
        showStatus(err.message || "Unable to connect to registration server.", "error");
      } finally {
        setButtonLoading(button, false, defaultLabel, "Creating account...");
      }
    }

    jobSeekerForm.addEventListener("submit", async (event) => {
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

      if (!isValid) {
        showStatus("Please fix the highlighted Job Seeker fields.", "error");
        return;
      }

      await submitRegistration(
        {
          account_type: "job_seeker",
          full_name: fullName,
          email,
          phone,
          password,
          confirm_password: confirmPassword,
        },
        jsSubmitBtn,
        "Create Account"
      );
    });

    companyForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      clearStatus();

      const companyName = coName.value.trim();
      const email = coEmail.value.trim();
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

      if (!email) {
        setFieldError(coEmail, "coEmailError", "Email address is required.");
        isValid = false;
      } else if (!isValidEmail(email)) {
        setFieldError(coEmail, "coEmailError", "Please enter a valid email address.");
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

      if (selectedCompanyFiles.length === 0) {
        setFieldError(coDocuments, "coDocumentsError", "Please upload at least one company verification document.");
        isValid = false;
      } else {
        setFieldError(coDocuments, "coDocumentsError", "");
      }

      if (!isValid) {
        showStatus("Please fix the highlighted Company fields.", "error");
        return;
      }

      await submitRegistration(
        {
          account_type: "company",
          company_name: companyName,
          email,
          phone,
          company_address: address,
          password,
          confirm_password: confirmPassword,
        },
        coSubmitBtn,
        "Create Account",
        selectedCompanyFiles
      );
    });

    updateSignupType();
  }
});
