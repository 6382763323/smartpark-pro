/* ==========================================================================
   SmartPark Pro — shared front-end behaviour
   Vanilla JavaScript, no build step required.
   ========================================================================== */

(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', function () {
        initSidebar();
        initAlerts();
        initClock();
        initPasswordToggle();
        initDemoCredentials();
        initPlateInputs();
        initActiveVehiclePicker();
        initSlotFilters();
        initSlotModal();
        initRefreshButtons();
        initPrintButtons();
        initLiveStatistics();
    });

    /* ---------- Responsive sidebar ---------- */
    function initSidebar() {
        const toggle = document.getElementById('sidebarToggle');
        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('sidebarOverlay');
        if (!toggle || !sidebar || !overlay) return;

        const close = () => {
            sidebar.classList.remove('open');
            overlay.classList.remove('show');
        };

        toggle.addEventListener('click', () => {
            sidebar.classList.add('open');
            overlay.classList.add('show');
        });
        overlay.addEventListener('click', close);
        sidebar.querySelectorAll('a').forEach((link) => link.addEventListener('click', close));
        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape') close();
        });
    }

    /* ---------- Flash notification controls ---------- */
    function initAlerts() {
        document.querySelectorAll('[data-dismiss-alert]').forEach((button) => {
            button.addEventListener('click', () => button.closest('.app-alert').remove());
        });
        // Success and info messages auto-dismiss; errors stay until closed.
        document.querySelectorAll('.alert-success, .alert-info').forEach((alert) => {
            window.setTimeout(() => alert.remove(), 8000);
        });
    }

    /* ---------- Live clock in the top bar ---------- */
    function initClock() {
        const clock = document.getElementById('liveClock');
        if (!clock) return;
        const tick = () => {
            clock.textContent = new Date().toLocaleTimeString('en-IN', {
                hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true
            });
        };
        tick();
        window.setInterval(tick, 1000);
    }

    /* ---------- Login: show / hide password ---------- */
    function initPasswordToggle() {
        const button = document.getElementById('passwordToggle');
        const input = document.getElementById('password');
        const icon = document.getElementById('passwordIcon');
        if (!button || !input || !icon) return;

        button.addEventListener('click', () => {
            const revealing = input.type === 'password';
            input.type = revealing ? 'text' : 'password';
            icon.classList.toggle('fa-eye', !revealing);
            icon.classList.toggle('fa-eye-slash', revealing);
            button.setAttribute('aria-label', revealing ? 'Hide password' : 'Show password');
            input.focus();
        });
    }

    /* ---------- Login: clickable demo credentials ---------- */
    function initDemoCredentials() {
        const username = document.getElementById('username');
        const password = document.getElementById('password');
        if (!username || !password) return;

        document.querySelectorAll('.demo-chip').forEach((chip) => {
            chip.addEventListener('click', () => {
                username.value = chip.dataset.username || '';
                password.value = chip.dataset.password || '';
                password.type = 'password';
                const icon = document.getElementById('passwordIcon');
                if (icon) {
                    icon.classList.add('fa-eye');
                    icon.classList.remove('fa-eye-slash');
                }
                username.focus();
            });
        });
    }

    /* ---------- Registration plate inputs ---------- */
    function initPlateInputs() {
        document.querySelectorAll('.plate-input').forEach((input) => {
            input.addEventListener('input', () => {
                const start = input.selectionStart;
                input.value = input.value.toUpperCase().replace(/[^A-Z0-9 -]/g, '');
                input.setSelectionRange(start, start);
            });
            input.setAttribute('pattern', '[A-Za-z0-9 -]{5,20}');
            input.setAttribute('title', 'Use 5-20 letters, digits, spaces or hyphens (e.g. MH12AB1234)');
        });
    }

    /* ---------- Vehicle exit: pick an active vehicle ---------- */
    function initActiveVehiclePicker() {
        document.querySelectorAll('[data-plate]').forEach((button) => {
            button.addEventListener('click', () => {
                const field = document.getElementById('exitVehicle');
                if (field) field.value = button.dataset.plate;
                const time = document.getElementById('exitTime');
                if (time) time.focus();
            });
        });
    }

    /* ---------- Parking slots: filter chips ---------- */
    function initSlotFilters() {
        const filters = document.getElementById('slotFilters');
        if (!filters) return;

        const cards = Array.from(document.querySelectorAll('.slot-card'));
        const rows = Array.from(document.querySelectorAll('#slotsTable tbody tr'));

        filters.querySelectorAll('[data-filter]').forEach((button) => {
            button.addEventListener('click', () => {
                filters.querySelectorAll('[data-filter]').forEach((item) => item.classList.remove('active'));
                button.classList.add('active');
                const filter = button.dataset.filter;

                cards.forEach((card) => {
                    const matches = filter === 'all' ||
                        card.dataset.status === filter ||
                        card.dataset.type === filter;
                    card.classList.toggle('d-none', !matches);
                });
                rows.forEach((row) => {
                    const matches = filter === 'all' ||
                        row.dataset.status === filter ||
                        row.dataset.type === filter;
                    row.classList.toggle('d-none', !matches);
                });
            });
        });
    }

    /* ---------- Parking slots: details modal ---------- */
    function initSlotModal() {
        const modal = document.getElementById('slotModal');
        if (!modal) return;

        modal.addEventListener('show.bs.modal', (event) => {
            const trigger = event.relatedTarget;
            if (!trigger) return;

            const number = document.getElementById('modalSlotNumber');
            const type = document.getElementById('modalSlotType');
            const status = document.getElementById('modalSlotStatus');
            const vehicle = document.getElementById('modalSlotVehicle');
            const note = document.getElementById('modalSlotNote');

            if (number) number.textContent = trigger.dataset.slot || '—';
            if (type) type.textContent = trigger.dataset.type || '—';
            if (status) status.textContent = trigger.dataset.status || '—';
            if (vehicle) vehicle.textContent = trigger.dataset.vehicle || '—';
            if (note) {
                note.textContent = trigger.dataset.status === 'Occupied'
                    ? 'This bay will become available automatically when the parked vehicle exits.'
                    : 'This bay is available and is assigned automatically to the next matching vehicle entry.';
            }
        });
    }

    /* ---------- Refresh buttons ---------- */
    function initRefreshButtons() {
        const refresh = document.getElementById('refreshSlots');
        if (refresh) refresh.addEventListener('click', () => window.location.reload());
    }

    /* ---------- Print buttons ---------- */
    function initPrintButtons() {
        ['printReceipt', 'printReport'].forEach((id) => {
            const button = document.getElementById(id);
            if (button) button.addEventListener('click', () => window.print());
        });
    }

    /* ---------- Live dashboard statistics (JSON polling) ---------- */
    function initLiveStatistics() {
        const endpoint = document.body.dataset.liveStats;
        if (!endpoint || !document.querySelector('[data-stat]')) return;

        const update = async () => {
            try {
                const response = await fetch(endpoint, {
                    headers: { 'Accept': 'application/json' },
                    cache: 'no-store'
                });
                if (!response.ok) return;
                const stats = await response.json();

                document.querySelectorAll('[data-stat]').forEach((element) => {
                    const key = element.dataset.stat;
                    if (Object.prototype.hasOwnProperty.call(stats, key)) {
                        element.textContent = stats[key];
                    }
                });
                document.querySelectorAll('[data-progress]').forEach((bar) => {
                    const value = Number(stats.occupancy) || 0;
                    bar.style.width = value + '%';
                    bar.setAttribute('aria-valuenow', value);
                });
                const updated = document.getElementById('liveUpdated');
                if (updated) updated.textContent = 'Updated ' + (stats.server_time || 'just now');
            } catch (error) {
                // Keep the last rendered values if the network is unavailable.
                console.debug('SmartPark live stats refresh skipped:', error);
            }
        };

        update();
        window.setInterval(update, 15000);
    }
})();
