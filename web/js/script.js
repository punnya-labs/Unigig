document.addEventListener("DOMContentLoaded", () => {
  // Sample frontend demo data (clearly marked as demo data in the UI)
  const SAMPLE_JOBS = [
    {
      id: "job-1",
      title: "Evening Data Entry Associate",
      company: "Greenleaf Books & Stationery",
      location: "Kochi, Kerala",
      category: "Data Entry",
      type: "Part-Time • Evening",
      salary: "₹180 / hr",
      timing: "Mon–Fri, 5:00 PM – 8:00 PM",
      description:
        "Assist with updating inventory spreadsheets, catalog codes, and weekly supplier entries. Basic spreadsheet familiarity is helpful."
    },
    {
      id: "job-2",
      title: "Math & Science Tutor (Grades 8–10)",
      company: "BrightPath Study Centre",
      location: "Trivandrum, Kerala",
      category: "Part-Time Teaching",
      type: "Part-Time • Weekdays",
      salary: "₹300 / hr",
      timing: "4 days/week, 6:00 PM – 8:00 PM",
      description:
        "Lead small-group revision sessions and help students work through weekly practice problems in Mathematics and Science."
    },
    {
      id: "job-3",
      title: "Weekend Customer Support Executive",
      company: "CloudKart Local",
      location: "Remote",
      category: "Customer Support",
      type: "Remote • Weekend",
      salary: "₹6,500 / month",
      timing: "Sat–Sun, 10:00 AM – 4:00 PM",
      description:
        "Respond to order-tracking messages, delivery inquiries, and basic ticket escalations through chat and email support queues."
    },
    {
      id: "job-4",
      title: "Campus Parcel Delivery Partner",
      company: "QuickDrop Errands",
      location: "Kozhikode, Kerala",
      category: "Delivery Jobs",
      type: "Flexible Shifts",
      salary: "₹200 / hr + fuel",
      timing: "Choose 3-hour evening or weekend slots",
      description:
        "Handle scheduled stationery, document, and café parcel drop-offs between nearby student hostels and partner stores."
    },
    {
      id: "job-5",
      title: "Part-Time Office Assistant",
      company: "Harbourline Architecture Studio",
      location: "Kochi, Kerala",
      category: "Office Assistant",
      type: "Part-Time • Morning",
      salary: "₹8,000 / month",
      timing: "Mon–Fri, 9:00 AM – 1:00 PM",
      description:
        "Organize print submissions, answer front-desk phone calls, greet visitors, and maintain neat studio document folders."
    },
    {
      id: "job-6",
      title: "Registration Desk & Event Staff",
      company: "Malabar Cultural Collective",
      location: "Thrissur, Kerala",
      category: "Event Staff",
      type: "Weekend • Shift",
      salary: "₹1,200 / day",
      timing: "Upcoming Sat–Sun, 9:30 AM – 5:30 PM",
      description:
        "Support guest check-in, distribute attendee badges, and help direct visitors to workshop halls during the design showcase."
    }
  ];

  const EMERGENCY_GIGS = [
    {
      id: "emg-1",
      title: "Same-Day Trade Fair Check-In Helper",
      company: "Kochi Expo Services",
      location: "Edappally, Kochi",
      category: "Event Staff",
      type: "Emergency Gig • One-Day",
      salary: "₹1,400 / day",
      timing: "Tomorrow, 8:30 AM – 4:30 PM",
      description:
        "Urgent support needed for badge scanning, queue guidance, and booth registration assistance at the morning trade expo."
    },
    {
      id: "emg-2",
      title: "Urgent Catalog Spreadsheet Update",
      company: "Terracotta Home Goods",
      location: "Remote",
      category: "Data Entry",
      type: "Emergency Gig • Short-Term",
      salary: "₹950 flat pay",
      timing: "Complete within 24 hours",
      description:
        "Clean and verify 250 product SKU rows, price updates, and category labels ahead of the weekend storefront launch."
    },
    {
      id: "emg-3",
      title: "Evening Bakery Delivery Assistant",
      company: "Oat & Crumb Bakehouse",
      location: "Panampilly Nagar, Kochi",
      category: "Delivery Jobs",
      type: "Emergency Gig • Evening",
      salary: "₹700 / shift",
      timing: "Today, 5:30 PM – 9:30 PM",
      description:
        "Assist with local cake box and bread bag deliveries within a 5 km radius during peak evening pre-order hours."
    }
  ];

  // Active job datasets (populated from PostgreSQL API when served via Django; falls back to sample data offline)
  let activeJobs = [...SAMPLE_JOBS];
  let activeEmergencyGigs = [...EMERGENCY_GIGS];

  // State
  let activeCategory = "All";
  let keywordQuery = "";
  let locationQuery = "";

  // DOM References
  const mobileMenuToggle = document.getElementById("mobileMenuToggle");
  const primaryNav = document.getElementById("primaryNav");
  const heroSearchForm = document.getElementById("heroSearchForm");
  const searchKeywordInput = document.getElementById("searchKeyword");
  const searchLocationInput = document.getElementById("searchLocation");
  const jobsGrid = document.getElementById("jobsGrid");
  const jobsCountLabel = document.getElementById("jobsCountLabel");
  const jobsEmptyState = document.getElementById("jobsEmptyState");
  const clearFiltersBtn = document.getElementById("clearFiltersBtn");
  const emergencyGrid = document.getElementById("emergencyGrid");
  const filterChips = document.querySelectorAll(".filter-chip");
  const categoryCards = document.querySelectorAll(".category-card");
  const quickTags = document.querySelectorAll(".quick-tag");

  // Modal References
  const detailModal = document.getElementById("detailModal");
  const closeDetailModal = document.getElementById("closeDetailModal");
  const dismissDetailModal = document.getElementById("dismissDetailModal");
  const modalBadge = document.getElementById("modalBadge");
  const modalJobTitle = document.getElementById("modalJobTitle");
  const modalCompany = document.getElementById("modalCompany");
  const modalLocation = document.getElementById("modalLocation");
  const modalType = document.getElementById("modalType");
  const modalPay = document.getElementById("modalPay");
  const modalTiming = document.getElementById("modalTiming");
  const modalDescription = document.getElementById("modalDescription");
  const applyToJob = document.getElementById("applyToJob");
  const loginToApply = document.getElementById("loginToApply");
  const applicationMessage = document.getElementById("applicationMessage");
  let currentGigId = null;
  let lastFocusedTrigger = null;

  // Escape helper for safe HTML insertion
  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => {
      const map = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
      };
      return map[char];
    });
  }

  // ==================== MOBILE NAVIGATION ====================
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
      const nextState = !primaryNav.classList.contains("is-open");
      setMenuOpen(nextState);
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

  // ==================== RENDER JOBS ====================
  function createJobCardHtml(job) {
    return `
      <article class="job-card">
        <div>
          <div class="job-card-top">
            <span class="job-badge">${escapeHtml(job.type)}</span>
            <span class="job-category-pill">${escapeHtml(job.category)}</span>
          </div>
          <h3>${escapeHtml(job.title)}</h3>
          <p class="job-company">${escapeHtml(job.company)}</p>
          <ul class="job-meta">
            <li>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
                <circle cx="12" cy="10" r="3"></circle>
              </svg>
              <span>${escapeHtml(job.location)}</span>
            </li>
            <li>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <circle cx="12" cy="12" r="10"></circle>
                <polyline points="12 6 12 12 16 14"></polyline>
              </svg>
              <span>${escapeHtml(job.timing)}</span>
            </li>
          </ul>
        </div>
        <div class="job-card-footer">
          <span class="job-salary">${escapeHtml(job.salary)}</span>
          <button type="button" class="btn-primary" data-open-item="${escapeHtml(job.id)}">Apply Now</button>
        </div>
      </article>
    `;
  }

  function renderJobs() {
    if (!jobsGrid) return;
    const kw = keywordQuery.trim().toLowerCase();
    const loc = locationQuery.trim().toLowerCase();

    const filtered = activeJobs.filter((job) => {
      const matchesCategory = activeCategory === "All" || job.category === activeCategory;
      const matchesKeyword =
        !kw ||
        job.title.toLowerCase().includes(kw) ||
        job.company.toLowerCase().includes(kw) ||
        job.category.toLowerCase().includes(kw) ||
        job.type.toLowerCase().includes(kw) ||
        job.location.toLowerCase().includes(kw);
      const matchesLocation = !loc || job.location.toLowerCase().includes(loc);
      return matchesCategory && matchesKeyword && matchesLocation;
    });

    if (filtered.length === 0) {
      jobsGrid.innerHTML = "";
      if (jobsEmptyState) jobsEmptyState.hidden = false;
    } else {
      jobsGrid.innerHTML = filtered.map(createJobCardHtml).join("");
      if (jobsEmptyState) jobsEmptyState.hidden = true;
    }

    if (jobsCountLabel) {
      const noun = filtered.length === 1 ? "opportunity" : "opportunities";
      jobsCountLabel.textContent = `Showing ${filtered.length} ${noun}`;
    }
  }

  // ==================== RENDER EMERGENCY GIGS ====================
  function renderEmergencyGigs() {
    if (!emergencyGrid) return;
    emergencyGrid.innerHTML = activeEmergencyGigs.map(
      (gig) => `
      <article class="emergency-card">
        <div>
          <span class="job-badge job-badge--emergency">
            <svg width="11" height="11" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
              <path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z"></path>
            </svg>
            Emergency Gig
          </span>
          <h3>${escapeHtml(gig.title)}</h3>
          <p class="job-company">${escapeHtml(gig.company)}</p>
          <ul class="job-meta">
            <li>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
                <circle cx="12" cy="10" r="3"></circle>
              </svg>
              <span>${escapeHtml(gig.location)}</span>
            </li>
            <li>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <circle cx="12" cy="12" r="10"></circle>
                <polyline points="12 6 12 12 16 14"></polyline>
              </svg>
              <span>${escapeHtml(gig.timing)}</span>
            </li>
          </ul>
        </div>
        <div class="emergency-card-footer">
          <span class="job-salary">${escapeHtml(gig.salary)}</span>
          <button type="button" class="btn-secondary" data-open-item="${escapeHtml(gig.id)}">View Details</button>
        </div>
      </article>
    `
    ).join("");
  }

  // ==================== FILTER & SEARCH INTERACTIONS ====================
  function setActiveCategoryChip(category) {
    activeCategory = category;
    filterChips.forEach((chip) => {
      const isMatch = chip.getAttribute("data-filter-category") === category;
      chip.classList.toggle("is-active", isMatch);
    });
  }

  filterChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      setActiveCategoryChip(chip.getAttribute("data-filter-category") || "All");
      renderJobs();
    });
  });

  categoryCards.forEach((card) => {
    card.addEventListener("click", () => {
      const category = card.getAttribute("data-category") || "All";
      keywordQuery = "";
      locationQuery = "";
      if (searchKeywordInput) searchKeywordInput.value = "";
      if (searchLocationInput) searchLocationInput.value = "";
      setActiveCategoryChip(category);
      renderJobs();
      const jobsSection = document.getElementById("jobs");
      if (jobsSection) jobsSection.scrollIntoView({ behavior: "smooth" });
    });
  });

  quickTags.forEach((tag) => {
    tag.addEventListener("click", () => {
      const term = tag.getAttribute("data-search-term") || "";
      if (searchKeywordInput) searchKeywordInput.value = term;
      keywordQuery = term;
      locationQuery = "";
      if (searchLocationInput) searchLocationInput.value = "";
      setActiveCategoryChip("All");
      renderJobs();
      const jobsSection = document.getElementById("jobs");
      if (jobsSection) jobsSection.scrollIntoView({ behavior: "smooth" });
    });
  });

  if (heroSearchForm) {
    heroSearchForm.addEventListener("submit", (event) => {
      event.preventDefault();
      keywordQuery = searchKeywordInput ? searchKeywordInput.value : "";
      locationQuery = searchLocationInput ? searchLocationInput.value : "";
      setActiveCategoryChip("All");
      renderJobs();
      const jobsSection = document.getElementById("jobs");
      if (jobsSection) jobsSection.scrollIntoView({ behavior: "smooth" });
    });
  }

  if (clearFiltersBtn) {
    clearFiltersBtn.addEventListener("click", () => {
      keywordQuery = "";
      locationQuery = "";
      if (searchKeywordInput) searchKeywordInput.value = "";
      if (searchLocationInput) searchLocationInput.value = "";
      setActiveCategoryChip("All");
      renderJobs();
    });
  }

  // ==================== DETAIL MODAL ====================
  function openModalForItem(itemId, triggerEl) {
    if (!detailModal) return;
    const item =
      activeJobs.find((job) => job.id === itemId) ||
      activeEmergencyGigs.find((gig) => gig.id === itemId);
    if (!item) return;

    const isEmergency = item.id.startsWith("emg-");
    lastFocusedTrigger = triggerEl || null;

    if (modalBadge) {
      modalBadge.textContent = isEmergency ? "Emergency Gig" : item.category;
      modalBadge.className = isEmergency ? "job-badge job-badge--emergency" : "job-badge";
    }
    if (modalJobTitle) modalJobTitle.textContent = item.title;
    if (modalCompany) modalCompany.textContent = item.company;
    if (modalLocation) modalLocation.textContent = item.location;
    if (modalType) modalType.textContent = item.type;
    if (modalPay) modalPay.textContent = item.salary;
    if (modalTiming) modalTiming.textContent = item.timing;
    if (modalDescription) modalDescription.textContent = item.description;
    currentGigId = item.id.startsWith("db-") ? item.id.slice(3) : null;
    if (applyToJob) {
      applyToJob.hidden = !currentGigId;
      applyToJob.disabled = false;
      applyToJob.textContent = "Apply now";
    }
    if (loginToApply) loginToApply.hidden = Boolean(currentGigId);
    if (applicationMessage) {
      applicationMessage.textContent = currentGigId
        ? "Apply with your job seeker account. Keep your profile and résumé updated for employers."
        : "This is a sample listing preview. Live applications are available on published jobs.";
    }

    detailModal.hidden = false;
    if (closeDetailModal) closeDetailModal.focus();
  }

  function closeModal() {
    if (!detailModal) return;
    detailModal.hidden = true;
    if (lastFocusedTrigger) {
      lastFocusedTrigger.focus();
      lastFocusedTrigger = null;
    }
  }

  document.addEventListener("click", (event) => {
    const trigger = event.target.closest("[data-open-item]");
    if (trigger) {
      openModalForItem(trigger.getAttribute("data-open-item"), trigger);
    }
  });

  if (closeDetailModal) closeDetailModal.addEventListener("click", closeModal);
  if (dismissDetailModal) dismissDetailModal.addEventListener("click", closeModal);
  if (applyToJob) {
    applyToJob.addEventListener("click", async () => {
      if (!currentGigId) return;
      applyToJob.disabled = true;
      applyToJob.textContent = "Applying…";
      try {
        await fetch("/api/auth/csrf/", { credentials: "include" });
        const token = document.cookie.match(/(?:^|; )csrftoken=([^;]*)/);
        const response = await fetch(`/api/public/gigs/${currentGigId}/apply/`, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json", "X-CSRFToken": token ? decodeURIComponent(token[1]) : "" },
          body: JSON.stringify({}),
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
          if ([401, 403].includes(response.status) && loginToApply) loginToApply.hidden = false;
          throw new Error(data.detail || "Sign in with a job seeker account before applying.");
        }
        applyToJob.textContent = "Application sent";
        if (applicationMessage) applicationMessage.textContent = "Your application was sent. You can follow it from your job seeker dashboard.";
      } catch (error) {
        applyToJob.disabled = false;
        applyToJob.textContent = "Apply now";
        if (applicationMessage) applicationMessage.textContent = error.message || "Sign in with a job seeker account before applying.";
        if (/sign in|job seeker account/i.test(applicationMessage?.textContent || "")) {
          if (loginToApply) loginToApply.hidden = false;
        }
      }
    });
  }
  if (detailModal) {
    detailModal.addEventListener("click", (event) => {
      if (event.target === detailModal) closeModal();
    });
  }
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && detailModal && !detailModal.hidden) {
      closeModal();
    }
  });

  // Load live open gigs & announcements from PostgreSQL API
  async function loadLiveMarketplace() {
    try {
      const [gigsRes, annRes] = await Promise.all([
        fetch("/api/public/gigs/"),
        fetch("/api/public/announcements/"),
      ]);
      if (gigsRes.ok) {
        const gigsData = await gigsRes.json();
        const rows = Array.isArray(gigsData.results) ? gigsData.results : [];
        activeJobs = rows.filter((g) => g.gig_type !== "urgent");
        activeEmergencyGigs = rows.filter((g) => g.gig_type === "urgent");
        renderJobs();
        renderEmergencyGigs();
      }
      if (annRes.ok) {
        const annData = await annRes.json();
        const list = Array.isArray(annData.results) ? annData.results : [];
        if (list.length > 0 && !document.getElementById("liveAnnouncementBar")) {
          const top = list[0];
          const bar = document.createElement("div");
          bar.id = "liveAnnouncementBar";
          bar.setAttribute("role", "status");
          bar.style.cssText =
            "background:#F3E3B8;border-bottom:1px solid #E3D09E;color:#2B312A;padding:10px 18px;text-align:center;font-size:0.86rem;font-weight:700;";
          bar.textContent = `${top.title}: ${top.message}`;
          const header = document.getElementById("siteHeader");
          if (header && header.parentNode) {
            header.parentNode.insertBefore(bar, header.nextSibling);
          }
        }
      }
    } catch (_err) {
      // Offline / file:// preview keeps clearly-marked sample demo data
    }
  }

  // Initial render
  renderJobs();
  renderEmergencyGigs();
  loadLiveMarketplace();
});
