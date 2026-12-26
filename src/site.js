const menu = document.querySelector('.menu-toggle');
const header = menu.closest('header');
function toggleMenu(open) {
  header.toggleAttribute('data-menu', open);
  menu.setAttribute('aria-expanded', String(open));
}
menu.onclick = () => toggleMenu(!header.hasAttribute('data-menu'));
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
ddButton.onclick = () => { dd.removeAttribute('data-shut'); setProducts(wide.matches || !dd.hasAttribute('data-open')); };
dd.addEventListener('mouseenter', () => { if (wide.matches) { dd.removeAttribute('data-shut'); setProducts(true); } });
dd.addEventListener('mouseleave', () => { if (wide.matches) setProducts(false); });
dd.addEventListener('focusout', event => { if (!dd.contains(event.relatedTarget)) { dd.removeAttribute('data-shut'); setProducts(false); } });
dd.addEventListener('keydown', event => {
  if (event.key !== 'Escape' || !dd.hasAttribute('data-open')) return;
  event.stopPropagation();
  setProducts(false); dd.setAttribute('data-shut', ''); ddButton.focus();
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
  contact.onsubmit = event => {
    event.preventDefault();
    const values = new FormData(contact);
    const body = [values.get('message'), values.get('name'), values.get('email')].join('\n\n');
    location.href = 'mailto:' + contact.dataset.mailto + '?subject=' +
      encodeURIComponent(values.get('topic')) + '&body=' + encodeURIComponent(body);
    contact.querySelector('.form-ok').style.display = 'flex';
  };
}
