
document.addEventListener("DOMContentLoaded", () => {
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    const desktopToggle = document.getElementById("menuToggle");

    // Check required elements
    if (!sidebar || !desktopToggle) {
        console.error("Sidebar or desktop toggle button not found.");
        return;
    }

    // Refresh Lucide icons
    function updateIcons() {
        if (window.lucide) {
            window.lucide.createIcons();
        }
    }

    // Desktop: collapse or expand sidebar
    desktopToggle.addEventListener("click", () => {
        const collapsed =
            document.body.classList.toggle("sidebar-collapsed");

        desktopToggle.setAttribute(
            "aria-expanded",
            String(!collapsed)
        );

        desktopToggle.setAttribute(
            "aria-label",
            collapsed ? "Expand sidebar" : "Collapse sidebar"
        );

        updateIcons();
    });

    // Close overlay if it is left open
    if (overlay) {
        overlay.classList.remove("show");
    }

    // Reset leftover mobile menu state
    sidebar.classList.remove("open");
    document.body.style.overflow = "";

    // Initialize icons
    updateIcons();

    console.log("Desktop sidebar toggle initialized.");
});




/* =========================================
   NEON AI PORTFOLIO — INTERACTIONS
   ========================================= */

(() => {
    // Prevent duplicate initialization.
    if (window.__neonPortfolioInitialized) return;
    window.__neonPortfolioInitialized = true;

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    // Reveal content smoothly as it enters the viewport.
    const revealTargets = document.querySelectorAll(
        ".welcome-row, .stat-card, .project-card, " +
        ".skill-card, .content-card, .section-card, " +
        ".feature-card, .panel-card, .section-panel, " +
        ".contact-card"
    );

    if (!reducedMotion && "IntersectionObserver" in window) {
        const observer = new IntersectionObserver(
            (entries, currentObserver) => {
                entries.forEach((entry) => {
                    if (!entry.isIntersecting) return;

                    entry.target.classList.add("is-visible");
                    currentObserver.unobserve(entry.target);
                });
            },
            {
                threshold: 0.12,
                rootMargin: "0px 0px -35px 0px"
            }
        );

        revealTargets.forEach((element, index) => {
            element.classList.add("reveal-on-scroll");

            // Slight stagger, capped to avoid long delays.
            element.style.transitionDelay =
                `${Math.min(index % 5, 4) * 65}ms`;

            observer.observe(element);
        });
    }

    // Back-to-top button.
    let backToTop = document.querySelector(
        ".neon-back-to-top"
    );

    if (!backToTop) {
        backToTop = document.createElement("button");
        backToTop.type = "button";
        backToTop.className = "neon-back-to-top";
        backToTop.setAttribute("aria-label", "Back to top");
        backToTop.title = "Back to top";
        backToTop.textContent = "↑";
        document.body.appendChild(backToTop);
    }

    // Avoid attaching another click handler if button already exists.
    if (!backToTop.dataset.neonBound) {
        backToTop.dataset.neonBound = "true";

        backToTop.addEventListener("click", () => {
            window.scrollTo({
                top: 0,
                behavior: reducedMotion ? "auto" : "smooth"
            });
        });
    }

    // Update visibility without repeatedly attaching listeners.
    const updateBackToTop = () => {
        backToTop.classList.toggle(
            "is-visible",
            window.scrollY > 320
        );
    };

    if (!window.__neonScrollListenerAdded) {
        window.__neonScrollListenerAdded = true;

        window.addEventListener("scroll", updateBackToTop, {
            passive: true
        });
    }

    updateBackToTop();
})();





/* =========================================
   NEON HERO — TYPING EFFECT
   ========================================= */

(() => {
    if (window.__neonHeroInitialized) return;
    window.__neonHeroInitialized = true;

    const heading = document.querySelector("[data-typing]");
    if (!heading) return;

    const words = [
        "Data Analyst",
        "Data Scientist",
        "Machine Learning Engineer",
        "AI Enthusiast"
    ];

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    if (reducedMotion) {
        heading.textContent = words[0];
        return;
    }

    let wordIndex = 0;
    let charIndex = 0;
    let deleting = false;

    function type() {
        const word = words[wordIndex];

        heading.textContent = deleting
            ? word.slice(0, charIndex--)
            : word.slice(0, charIndex++);

        let delay = deleting ? 45 : 85;

        if (!deleting && charIndex > word.length) {
            deleting = true;
            delay = 1200;
        } else if (deleting && charIndex < 0) {
            deleting = false;
            charIndex = 0;
            wordIndex = (wordIndex + 1) % words.length;
            delay = 350;
        }

        window.setTimeout(type, delay);
    }

    type();
})();





/* Mouse-following glow */
(() => {
    if (window.__neonMouseGlowInitialized) return;
    window.__neonMouseGlowInitialized = true;

    if (
        window.matchMedia("(max-width: 760px)").matches ||
        window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
        return;
    }

    const glow = document.createElement("div");
    glow.className = "neon-mouse-glow";
    glow.setAttribute("aria-hidden", "true");
    document.body.appendChild(glow);

    let framePending = false;
    let pointerX = 0;
    let pointerY = 0;

    document.addEventListener("pointermove", (event) => {
        pointerX = event.clientX;
        pointerY = event.clientY;

        if (framePending) return;
        framePending = true;

        window.requestAnimationFrame(() => {
            glow.style.left = `${pointerX}px`;
            glow.style.top = `${pointerY}px`;
            framePending = false;
        });
    }, { passive: true });
})();




/* ===== Neon Skill Bar Animation ===== */
(() => {
    if (window.__neonSkillBarsInitialized) return;
    window.__neonSkillBarsInitialized = true;

    const bars = document.querySelectorAll(".skill-track span");
    if (!bars.length) return;

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    // Save original widths from existing inline styles.
    bars.forEach((bar) => {
        const width = bar.style.width;
        bar.dataset.targetWidth = width || "0%";

        if (!reducedMotion) {
            bar.style.width = "0";
        }
    });

    const animateBars = () => {
        bars.forEach((bar) => {
            bar.style.width = bar.dataset.targetWidth;
            bar.classList.add("is-skill-visible");
        });
    };

    if (reducedMotion || !("IntersectionObserver" in window)) {
        animateBars();
        return;
    }

    const section = document.querySelector(".bottom-grid");

    if (!section) {
        animateBars();
        return;
    }

    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (!entry.isIntersecting) return;

            animateBars();
            observer.disconnect();
        });
    }, { threshold: 0.15 });

    observer.observe(section);
})();



 
