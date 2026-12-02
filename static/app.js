/* Shared progressive-enhancement helpers. Loaded with `defer` from both the
   public and dashboard layouts so it is cached once across the whole site. */
(function () {
  "use strict";

  function reveal(wrapper) {
    wrapper.classList.add("is-loaded");
  }

  function observe(wrapper) {
    var image = wrapper.tagName === "IMG" ? wrapper : wrapper.querySelector("img");
    if (!image) {
      reveal(wrapper);
      return;
    }
    if (image.complete) {
      reveal(wrapper);
      return;
    }
    image.addEventListener("load", function () { reveal(wrapper); }, { once: true });
    image.addEventListener("error", function () { reveal(wrapper); }, { once: true });
  }

  function initImageSkeletons(root) {
    var scope = root || document;
    var wrappers = scope.classList && scope.classList.contains("image-skeleton")
      ? [scope]
      : scope.querySelectorAll(".image-skeleton");
    Array.prototype.forEach.call(wrappers, function (wrapper) {
      if (wrapper.dataset.imageSkeletonReady) return;
      wrapper.dataset.imageSkeletonReady = "1";
      observe(wrapper);
    });
  }

  // Public API so AJAX-swapped fragments (dashboard list results) can wire up
  // newly inserted images without a MutationObserver on the whole document.
  window.cfInitImageSkeletons = initImageSkeletons;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { initImageSkeletons(document); });
  } else {
    initImageSkeletons(document);
  }
})();

/* Google Consent Mode v2 banner. The inline script in shared/tracking.html has
   already set denied defaults; this only records the visitor's choice. */
(function () {
  "use strict";

  var STORAGE_KEY = "cf-consent";
  var banner = document.getElementById("cf-consent");

  function readChoice() {
    try { return localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }

  function saveChoice(value) {
    try { localStorage.setItem(STORAGE_KEY, value); } catch (e) {}
  }

  function updateConsent(granted) {
    var state = granted ? "granted" : "denied";
    var payload = {
      ad_storage: state,
      ad_user_data: state,
      ad_personalization: state,
      analytics_storage: state
    };
    if (typeof window.gtag === "function") {
      window.gtag("consent", "update", payload);
    } else if (window.dataLayer) {
      window.dataLayer.push(["consent", "update", payload]);
    }
    saveChoice(state);
  }

  function openBanner() {
    if (!banner) return;
    banner.hidden = false;
    var firstButton = banner.querySelector("[data-consent]");
    if (firstButton) {
      try { firstButton.focus({ preventScroll: true }); } catch (e) { firstButton.focus(); }
    }
  }

  if (banner) {
    var choice = readChoice();
    if (choice !== "granted" && choice !== "denied") {
      openBanner();
    }

    banner.addEventListener("click", function (event) {
      var button = event.target.closest("[data-consent]");
      if (!button) return;
      updateConsent(button.getAttribute("data-consent") === "granted");
      banner.hidden = true;
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll("[data-consent-open]"), function (opener) {
    opener.addEventListener("click", openBanner);
  });
})();
