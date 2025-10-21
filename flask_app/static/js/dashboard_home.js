// Scripts específicos do dashboard inicial

document.addEventListener('DOMContentLoaded', () => {
    pulseBadges();
});

function pulseBadges() {
    const badges = document.querySelectorAll('.cards-grid .badge');
    badges.forEach(badge => {
        badge.addEventListener('animationend', () => {
            badge.classList.remove('pulse');
        });

        badge.addEventListener('mouseenter', () => {
            badge.classList.add('pulse');
        });
    });
}
