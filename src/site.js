const menu = document.querySelector('.menu-toggle');
const header = menu.closest('header');
function toggleMenu(open) {
  header.toggleAttribute('data-menu', open);
  menu.setAttribute('aria-expanded', String(open));
}
menu.onclick = event => {
  const opening = !header.hasAttribute('data-menu');
  toggleMenu(opening);
  if (opening && event.detail === 0) ddButton.focus();
};
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && header.hasAttribute('data-menu')) {
    toggleMenu(false);
    menu.focus();
  }
});
header.querySelector('nav').onclick = event => { if (event.target.closest('a')) toggleMenu(false); };
const dd = document.querySelector('.dd');
const ddButton = dd.querySelector('button');
function setProducts(open) {
  dd.toggleAttribute('data-open', open);
  ddButton.setAttribute('aria-expanded', String(open));
}
const wide = matchMedia('(min-width: 981px)');
ddButton.onclick = event => setProducts((wide.matches && event.detail > 0) || !dd.hasAttribute('data-open'));
dd.addEventListener('mouseenter', () => { if (wide.matches) { setProducts(true); } });
dd.addEventListener('mouseleave', () => { if (wide.matches) setProducts(false); });
dd.addEventListener('focusout', event => { if (!dd.contains(event.relatedTarget)) { setProducts(false); } });
dd.addEventListener('keydown', event => {
  if (event.key !== 'Escape' || !dd.hasAttribute('data-open')) return;
  event.stopPropagation();
  setProducts(false); ddButton.focus();
});

const tabs = [...document.querySelectorAll('.slider .tab')];
const slides = [...document.querySelectorAll('.slider .slide')];
if (tabs.length) {
  let active = 0;
  function show(index) {
    active = (index + tabs.length) % tabs.length;
    tabs.forEach((tab, i) => {
      tab.setAttribute('aria-selected', String(i === active));
      tab.tabIndex = i === active ? 0 : -1;
      slides[i].classList.toggle('on', i === active);
      slides[i].inert = i !== active;
    });
  }
  tabs.forEach((tab, i) => {
    slides[i].id = 'slide-' + i;
    tab.setAttribute('aria-controls', slides[i].id);
    tab.onclick = () => show(i);
    tab.onkeydown = event => {
      const positions = {ArrowLeft:i-1, ArrowRight:i+1, Home:0, End:tabs.length-1};
      if (!Object.hasOwn(positions, event.key)) return;
      event.preventDefault();
      show(positions[event.key]);
      tabs[active].focus();
    };
  });
  document.querySelector('[data-prev]').onclick = () => show(active - 1);
  document.querySelector('[data-next]').onclick = () => show(active + 1);
  show(0);
  // Automatic rotation: stops on hover, focus, reduced motion, or the pause button.
  const slider = document.querySelector('.slider');
  const pause = slider.querySelector('[data-pause]');
  let stopped = matchMedia('(prefers-reduced-motion: reduce)').matches;

  function label() {
    slider.toggleAttribute('data-paused', stopped);
    pause.setAttribute('aria-label', stopped ? 'Play slides' : 'Pause slides');
    pause.toggleAttribute('data-stopped', stopped);
  }
  pause.onclick = () => { stopped = !stopped; label(); };
  setInterval(() => {
    if (!stopped && !slider.matches(':hover, :focus-within') && !document.hidden) show(active + 1);
  }, 7000);
  label();
}

for (const strip of document.querySelectorAll('.pgrid, .why')) {
  strip.addEventListener('keydown', event => {
    if (event.target !== strip || strip.scrollWidth <= strip.clientWidth) return;
    if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return;
    event.preventDefault();
    const step = strip.children[1].offsetLeft - strip.children[0].offsetLeft;
    strip.scrollBy({left: event.key === 'ArrowRight' ? step : -step, behavior: 'instant'});
  });
}

const contact = document.querySelector('form.form-card');
if (contact) {
  const button = contact.querySelector('[type=submit]');
  const sent = contact.querySelector('.form-ok');
  const failed = contact.querySelector('.form-bad');
  const label = button.textContent;
  const picks = contact.querySelectorAll('[name=products]');
  const wanted = new URLSearchParams(location.search).get('product');
  for (const pick of picks) pick.checked = pick.value === wanted || picks.length === 1;
  contact.onsubmit = async event => {
    event.preventDefault();
    if (button.disabled) return;
    const data = Object.fromEntries(new FormData(contact));
    if (picks.length) {
      data.products = [...picks].filter(pick => pick.checked).map(pick => pick.value);
      contact.querySelector('fieldset .field-err').style.display = data.products.length ? 'none' : 'block';
      if (!data.products.length) return picks[0].focus();
    }
    button.disabled = true;
    button.textContent = 'Sending…';
    sent.style.display = 'none';
    failed.hidden = true;
    let ok = false;
    try {
      const response = await fetch(contact.dataset.api, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data),
        signal: AbortSignal.timeout(30000)
      });
      ok = response.ok;
    } catch {}
    button.disabled = false;
    button.textContent = label;
    if (ok) {
      contact.reset();
      sent.style.display = 'flex';
    } else {
      failed.hidden = false;
    }
  };
}
