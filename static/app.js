/**
 * Indian Railways Reservation System - Interactive Client Logic
 */

document.addEventListener("DOMContentLoaded", () => {
  // Mobile Navigation Drawer Toggle
  const mobileToggle = document.getElementById("mobileToggle");
  const navMenu = document.getElementById("navMenu");
  if (mobileToggle && navMenu) {
    mobileToggle.addEventListener("click", () => {
      navMenu.classList.toggle("open");
    });
  }

  // Sticky Navbar Blur on Scroll
  const header = document.querySelector(".site-header");
  if (header) {
    window.addEventListener("scroll", () => {
      if (window.scrollY > 40) {
        header.classList.add("scrolled");
      } else {
        header.classList.remove("scrolled");
      }
    });
  }

  // Station Swap Button Logic
  const swapBtn = document.getElementById("swapStationsBtn");
  const sourceInput = document.getElementById("sourceInput");
  const destinationInput = document.getElementById("destInput");

  if (swapBtn && sourceInput && destinationInput) {
    swapBtn.addEventListener("click", () => {
      const temp = sourceInput.value;
      sourceInput.value = destinationInput.value;
      destinationInput.value = temp;

      // Temporary visual rotation
      swapBtn.style.transform = "rotate(180deg)";
      setTimeout(() => {
        swapBtn.style.transform = "";
      }, 300);
    });
  }

  // Search Form Validation: From & To cannot be identical
  const searchForms = document.querySelectorAll(".train-search-form");
  searchForms.forEach(form => {
    form.addEventListener("submit", (e) => {
      const src = form.querySelector('[name="source"]')?.value.trim().toLowerCase();
      const dst = form.querySelector('[name="destination"]')?.value.trim().toLowerCase();
      if (src && dst && src === dst) {
        e.preventDefault();
        alert("Origin and destination stations cannot be the same. Please select different stations.");
      }
    });
  });

  // Dynamic Fare Calculation on Booking Desk
  const trainSelect = document.getElementById("bookTrainSelect");
  const classSelect = document.getElementById("bookClassSelect");
  const quotaSelect = document.getElementById("bookQuotaSelect");

  const fareBaseEl = document.getElementById("calcBaseFare");
  const fareResEl = document.getElementById("calcResCharge");
  const fareTatkalEl = document.getElementById("calcTatkalCharge");
  const fareTotalEl = document.getElementById("calcTotalFare");

  function updateDynamicFare() {
    if (!trainSelect || !classSelect) return;
    const selectedOption = trainSelect.options[trainSelect.selectedIndex];
    if (!selectedOption || !selectedOption.value) return;

    const basePrice = parseInt(selectedOption.dataset.fareBase || "380", 10);
    const travelClass = classSelect.value || "SL";
    const quota = quotaSelect ? quotaSelect.value : "General";

    const multipliers = { "SL": 1.0, "3A": 2.2, "2A": 3.4, "1A": 5.0, "CC": 1.8 };
    const mult = multipliers[travelClass] || 1.0;
    const base = Math.round(basePrice * mult);
    const resCharge = travelClass.includes("A") ? 40 : 20;
    const superfast = 45;
    const tatkal = quota === "Tatkal" ? 150 : 0;
    const total = base + resCharge + superfast + tatkal;

    if (fareBaseEl) fareBaseEl.textContent = `₹${base}`;
    if (fareResEl) fareResEl.textContent = `₹${resCharge + superfast}`;
    if (fareTatkalEl) fareTatkalEl.textContent = `₹${tatkal}`;
    if (fareTotalEl) fareTotalEl.textContent = `₹${total}`;
  }

  if (trainSelect) trainSelect.addEventListener("change", updateDynamicFare);
  if (classSelect) classSelect.addEventListener("change", updateDynamicFare);
  if (quotaSelect) quotaSelect.addEventListener("change", updateDynamicFare);

  // Initialize fare calculation on load
  updateDynamicFare();

  // Copy PNR Helper
  window.copyPNR = function(pnr, button) {
    if (!pnr) return;
    navigator.clipboard.writeText(pnr).then(() => {
      const originalText = button.textContent;
      button.textContent = "✓ Copied!";
      button.style.backgroundColor = "#ecfdf5";
      button.style.color = "#059669";
      setTimeout(() => {
        button.textContent = originalText;
        button.style.backgroundColor = "";
        button.style.color = "";
      }, 2000);
    }).catch(() => {
      prompt("Copy your PNR:", pnr);
    });
  };

  // BFS Route Finder Interactive Tool on Data Structures page
  const routeForm = document.getElementById("route-form");
  if (routeForm) {
    routeForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const source = document.getElementById("route-source").value;
      const destination = document.getElementById("route-destination").value;
      const resultBox = document.getElementById("route-result");
      const pathVisual = document.getElementById("route-path-visual");

      if (resultBox) {
        resultBox.innerHTML = '<span style="color:#0c4da2;">Traversing railway graph using Breadth-First Search (BFS)...</span>';
      }

      try {
        const resp = await fetch(`/api/route?source=${encodeURIComponent(source)}&destination=${encodeURIComponent(destination)}`);
        const data = await resp.json();

        if (data.found && data.path) {
          resultBox.innerHTML = `<strong>Route Found (${data.hops} hops / ${data.stations_count} stations):</strong>`;
          if (pathVisual) {
            pathVisual.innerHTML = data.path.map((station, idx) => `
              <div class="path-node-chip">
                <span class="node-num">${idx + 1}</span>
                <span class="node-name">${station}</span>
              </div>
              ${idx < data.path.length - 1 ? '<span class="path-connector">➔</span>' : ''}
            `).join("");
          }
        } else {
          resultBox.innerHTML = `<span style="color:#dc2626;">${data.message || 'No direct route found in sample graph.'}</span>`;
          if (pathVisual) pathVisual.innerHTML = "";
        }
      } catch (err) {
        if (resultBox) {
          resultBox.textContent = "Error communicating with server route API.";
        }
      }
    });
  }

  // Auto dismiss flash alerts after 5 seconds
  const flashAlerts = document.querySelectorAll(".flash-alert");
  flashAlerts.forEach(alert => {
    setTimeout(() => {
      alert.style.opacity = "0";
      alert.style.transform = "translateX(50px)";
      setTimeout(() => alert.remove(), 300);
    }, 5000);
  });
});
