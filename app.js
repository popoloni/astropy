'use strict';

const menu = document.getElementById('menu');
function closeMenu() {
  menu.setAttribute('aria-expanded', 'false');
}
menu.addEventListener('click', () => {
  menu.setAttribute('aria-expanded', String(menu.getAttribute('aria-expanded') !== 'true'));
});
document.addEventListener('click', event => {
  if (!menu.contains(event.target)) closeMenu();
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
    closeMenu();
    menu.focus();
  }
});
document.addEventListener('focusin', event => {
  if (!event.target.closest('nav')) closeMenu();
});

const links = [...document.querySelectorAll('nav a[href^="#"]:not(.brand)')];
function highlightSection() {
  const marker = document.querySelector('header').offsetHeight + 64;
  let active = links[0];
  for (const link of links) {
    if (document.querySelector(link.hash).getBoundingClientRect().top <= marker) active = link;
  }
  if (active.hasAttribute('aria-current')) return;
  links.forEach(link => link.removeAttribute('aria-current'));
  active.setAttribute('aria-current','location');
}
window.addEventListener('scroll', highlightSection, {passive: true});
window.addEventListener('resize', highlightSection);
highlightSection();

const stacked = window.matchMedia('(max-width: 800px)');
const steps = [...document.querySelectorAll('.steps details')];
const preview = document.getElementById('preview');
const shot = document.getElementById('shot');

function displayStep(step) {
  steps.forEach(item => { item.open = item === step; });
  preview.href = 'assets/' + step.dataset.shot + '.webp';
  shot.alt = step.dataset.alt;
  shot.src = preview.href;
  if (stacked.matches) {
    // Keep the example beside its own explanation on a narrow display.
    step.append(preview);
  }
}
steps.forEach(step => {
  step.querySelector('summary').addEventListener('click', event => {
    event.preventDefault();
    displayStep(step);
    if (step.contains(preview)) step.scrollIntoView({block: 'start'});
  });
});
function layoutTour() {
  if (stacked.matches) {
    document.querySelector('.steps details[open]').append(preview);
  } else {
    document.querySelector('.tour').prepend(preview);
  }
}
layoutTour();
stacked.addEventListener('change', layoutTour);

const select = document.getElementById('scope');
const field = document.querySelector('.frame');
const specs = document.getElementById('specs');
const degrees = value => String(Number(value.toFixed(3))) + '°';
function updateField() {
  const data = select.selectedOptions[0].dataset;
  const w = Number(data.width), h = Number(data.height);
  field.style.width = (100 * w / 4) + '%';
  field.style.height = (100 * h / 2.75) + '%';
  const mount = 'eq' in data ? 'Alt/Az and EQ' : 'Alt/Az';
  specs.textContent = degrees(w) + ' × ' + degrees(h) + '  ·  ' + mount;
}
select.addEventListener('change', updateField);
window.addEventListener('pageshow', updateField);
updateField();
