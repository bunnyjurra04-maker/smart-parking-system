// ======================================
// SMART PARKING MANAGEMENT SYSTEM
// JavaScript Functionality
// ======================================

// Confirm before cancelling a booking
function confirmCancel() {
    return confirm(
        "Are you sure you want to cancel this parking booking?"
    );
}

// Confirm before changing parking slot status
function confirmSlotChange() {
    return confirm(
        "Are you sure you want to change this parking slot status?"
    );
}

// Automatically hide flash messages
document.addEventListener("DOMContentLoaded", function () {

    const alerts = document.querySelectorAll(".alert");

    alerts.forEach(function (alert) {

        setTimeout(function () {

            if (typeof bootstrap !== "undefined") {
                const alertInstance =
                    bootstrap.Alert.getOrCreateInstance(alert);

                alertInstance.close();
            }

        }, 5000);

    });

});

// Password confirmation validation
document.addEventListener("DOMContentLoaded", function () {

    const registerForm = document.querySelector(
        "#registerForm"
    );

    if (registerForm) {

        registerForm.addEventListener("submit", function (event) {

            const password = document.querySelector(
                "#password"
            ).value;

            const confirmPassword = document.querySelector(
                "#confirm_password"
            ).value;

            if (password !== confirmPassword) {

                event.preventDefault();

                alert("Passwords do not match. Please try again.");

            }

        });

    }

});

// ======================================
// LIVE PARKING AVAILABILITY
// Automatically refresh every 5 seconds
// ======================================

async function updateParkingAvailability() {

    try {

        const response = await fetch("/api/parking-slots", {
            cache: "no-store"
        });

        if (!response.ok) {
            throw new Error("Unable to fetch parking details");
        }

        const data = await response.json();

        if (!data.success) return;

        let availableCount = 0;
        let occupiedCount = 0;

        data.slots.forEach(function(slot) {

            const card = document.querySelector(
                `[data-slot-card][data-slot-id="${slot.id}"]`
            );

            if (!card) return;

            const status = card.querySelector(".slot-status");
            const button = card.querySelector("[data-book-button]");

            if (slot.is_available) {

                availableCount++;

                card.classList.remove("slot-occupied");
                card.classList.add("slot-available");

                status.textContent = "Available";
                status.className = "badge slot-status bg-success";

                button.textContent = "Book Slot";
                button.className = "btn btn-sm w-100 btn-success";
                button.disabled = false;

            } else {

                occupiedCount++;

                card.classList.remove("slot-available");
                card.classList.add("slot-occupied");

                status.textContent = "Occupied";
                status.className = "badge slot-status bg-danger";

                button.textContent = "Unavailable";
                button.className = "btn btn-sm w-100 btn-secondary";
                button.disabled = true;

            }

        });

        document.getElementById("totalSlots").textContent =
            data.slots.length;

        document.getElementById("availableCount").textContent =
            availableCount;

        document.getElementById("occupiedCount").textContent =
            occupiedCount;

    } catch (error) {

        console.error("Parking update error:", error);

    }

}

// Start automatic updates

document.addEventListener("DOMContentLoaded", function() {

    if (document.getElementById("parkingGrid")) {

        updateParkingAvailability();

        setInterval(updateParkingAvailability, 5000);

    }

});

// ======================================
// ADMIN BOOKING SEARCH
// ======================================

document.addEventListener("DOMContentLoaded", function () {

    const searchInput = document.getElementById("bookingSearch");

    if (!searchInput) return;

    const table = searchInput.closest("div")
        .nextElementSibling;

    const rows = table.querySelectorAll("tbody tr");

    searchInput.addEventListener("input", function () {

        const searchValue = searchInput.value.toLowerCase().trim();

        rows.forEach(function (row) {

            const rowText = row.textContent.toLowerCase();

            row.style.display = rowText.includes(searchValue)
                ? ""
                : "none";

        });

    });

});