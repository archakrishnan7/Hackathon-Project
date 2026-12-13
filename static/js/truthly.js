document.addEventListener("change", function (event) {
  const input = event.target;
  if (!input.matches('input[type="file"][accept], input[name="photo_or_video"]')) return;

  if (input.closest(".submission-form")) {
    const publishButton = input.closest("form").querySelector("[data-publish-button]");
    if (publishButton) publishButton.remove();
    const licenseCard = input.closest("form").querySelector("[data-license-card]");
    if (licenseCard) {
      licenseCard.innerHTML = "<strong>UNKNOWN</strong><p>License status unknown — publish requires a new image license check.</p>";
    }
  }

  const preview = document.querySelector("[data-image-preview]");
  if (!preview) return;

  const file = input.files && input.files[0];
  if (!file) {
    preview.innerHTML = "<p>No image selected.</p>";
    return;
  }

  if (file.type.startsWith("video/")) {
    const url = URL.createObjectURL(file);
    preview.innerHTML = '<video controls src="' + url + '"></video><p>' + escapeHtml(file.name) + "</p>";
    return;
  }

  if (!file.type.startsWith("image/")) {
    preview.innerHTML = "<p>Selected file: " + escapeHtml(file.name) + "</p>";
    return;
  }

  const reader = new FileReader();
  reader.addEventListener("load", function () {
    preview.innerHTML = '<img src="' + reader.result + '" alt="Preview of the selected image">';
  });
  reader.readAsDataURL(file);
});

function escapeHtml(value) {
  const element = document.createElement("div");
  element.textContent = value;
  return element.innerHTML;
}

document.addEventListener("submit", function (event) {
  if (!event.target.matches("[data-confirm-delete]")) return;
  if (!window.confirm("Delete this article? This will remove it from the public feed.")) {
    event.preventDefault();
  }
});

document.addEventListener("click", function (event) {
  const button = event.target.closest("[data-mobile-menu]");
  if (!button) return;
  const nav = document.getElementById("main-navigation");
  const open = button.getAttribute("aria-expanded") === "true";
  button.setAttribute("aria-expanded", String(!open));
  nav.classList.toggle("is-open", !open);
});

document.addEventListener("submit", function (event) {
  const form = event.target;
  if (!form.matches(".news-check-form")) return;
  const button = form.querySelector("[data-check-submit]");
  const loading = form.querySelector("[data-check-loading]");
  if (button) {
    button.disabled = true;
    button.textContent = "Saving news check…";
  }
  if (loading) loading.hidden = false;
});

document.addEventListener("change", function (event) {
  if (!event.target.matches('select[name="heard_from"]')) return;
  const field = document.querySelector(".conditional-source-field");
  if (field) field.hidden = event.target.value !== "other";
});

document.addEventListener("DOMContentLoaded", function () {
  const sourceSelect = document.querySelector('select[name="heard_from"]');
  if (sourceSelect) sourceSelect.dispatchEvent(new Event("change"));
});

document.addEventListener("DOMContentLoaded", function () {
  const input = document.querySelector('input[name="photo_or_video"]');
  const form = input && input.closest(".news-check-form");
  const preview = document.querySelector("[data-image-preview]");
  if (!input || !form || !preview) return;
  const field = input.closest(".field");
  if (field) {
    field.classList.add("media-drop-zone");
  }
  ["dragenter", "dragover"].forEach(function (type) {
    field && field.addEventListener(type, function (event) {
      event.preventDefault();
      field.classList.add("is-dragging");
    });
  });
  ["dragleave", "drop"].forEach(function (type) {
    field && field.addEventListener(type, function (event) {
      event.preventDefault();
      field.classList.remove("is-dragging");
    });
  });
  if (field) field.addEventListener("drop", function (event) {
    if (!event.dataTransfer.files.length) return;
    const transfer = new DataTransfer();
    transfer.items.add(event.dataTransfer.files[0]);
    input.files = transfer.files;
    input.dispatchEvent(new Event("change", {bubbles: true}));
  });
  document.addEventListener("paste", function (event) {
    const item = Array.from(event.clipboardData && event.clipboardData.items || []).find(function (entry) {
      return entry.type.startsWith("image/");
    });
    if (!item) return;
    const file = item.getAsFile();
    if (!file) return;
    const transfer = new DataTransfer();
    transfer.items.add(file);
    input.files = transfer.files;
    input.dispatchEvent(new Event("change", {bubbles: true}));
  });
});

document.addEventListener("DOMContentLoaded", function () {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const items = document.querySelectorAll(
    "main > section, main > .welcome, main > .detail, main > .form-page, " +
    ".story-card, .card, .evidence"
  );
  if (!("IntersectionObserver" in window)) {
    items.forEach(function (item) { item.classList.add("is-visible"); });
    return;
  }
  items.forEach(function (item) { item.classList.add("truthly-reveal"); });
  const observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.08 });
  items.forEach(function (item) { observer.observe(item); });
});

document.addEventListener("DOMContentLoaded", function () {
  const splash = document.querySelector("[data-truthly-splash]");
  if (!splash) return;

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const svg = splash.querySelector(".truthly-splash-art");
  const reveal = splash.querySelector("[data-truthly-splash-reveal]");
  const revealAnimation = splash.querySelector("[data-truthly-splash-animation]");
  const shapes = Array.from(
    splash.querySelectorAll(".truthly-splash-line path, .truthly-splash-line rect, .truthly-splash-line circle")
  );
  if (!svg || !reveal) return;

  document.body.classList.add("truthly-splash-active");

  let pointerPoint = null;
  let sequenceFinished = false;

  function convertPointerToSvg(event) {
    if (!event || event.pointerType === "touch") return null;
    const matrix = svg.getScreenCTM();
    if (!matrix) return null;
    const point = svg.createSVGPoint();
    point.x = event.clientX;
    point.y = event.clientY;
    const svgPoint = point.matrixTransform(matrix.inverse());
    return {
      x: Math.max(0, Math.min(440, svgPoint.x)),
      y: Math.max(0, Math.min(530, svgPoint.y)),
    };
  }

  splash.addEventListener("pointermove", function (event) {
    if (sequenceFinished) return;
    pointerPoint = convertPointerToSvg(event);
  });
  splash.addEventListener("pointerenter", function (event) {
    if (sequenceFinished) return;
    pointerPoint = convertPointerToSvg(event);
  });

  function finishSplash() {
    splash.classList.add("is-leaving");
    window.setTimeout(function () {
      splash.hidden = true;
      document.body.classList.remove("truthly-splash-active");
    }, reduceMotion ? 0 : 420);
  }

  if (reduceMotion) {
    shapes.forEach(function (shape) {
      shape.style.strokeDasharray = "none";
      shape.style.strokeDashoffset = "0";
    });
    reveal.setAttribute("r", "620");
    window.setTimeout(finishSplash, 180);
    return;
  }

  shapes.forEach(function (shape) {
    let length = 1;
    try {
      length = shape.getTotalLength();
    } catch (error) {
      length = 1;
    }
    shape.style.strokeDasharray = String(length);
    shape.style.strokeDashoffset = String(length);
  });

  window.requestAnimationFrame(function () {
    let lastShapeFinish = 0;
    shapes.forEach(function (shape, index) {
      const startDelay = index * 65;
      lastShapeFinish = Math.max(lastShapeFinish, startDelay + 900);
      window.setTimeout(function () {
        shape.style.transition = "stroke-dashoffset 900ms cubic-bezier(.4,0,.2,1)";
        shape.style.strokeDashoffset = "0";
      }, startDelay);
    });

    window.setTimeout(function () {
      sequenceFinished = true;
      const origin = pointerPoint || { x: 220, y: 265 };
      reveal.setAttribute("cx", origin.x.toFixed(1));
      reveal.setAttribute("cy", origin.y.toFixed(1));
      reveal.setAttribute("r", "0");
      if (revealAnimation && typeof revealAnimation.beginElement === "function") {
        revealAnimation.beginElement();
      } else {
        reveal.setAttribute("r", "620");
      }
      window.setTimeout(finishSplash, 980);
    }, lastShapeFinish + 160);
  });
});
