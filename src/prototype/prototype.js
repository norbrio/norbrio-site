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
header.querySelector('nav').onclick = () => toggleMenu(false);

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
}
const help = document.querySelector('.help-card');
if (help) help.onsubmit = event => {
  event.preventDefault();
  sessionStorage.setItem('help-topic', help.elements.topic.value);
  location.href = 'contact.html';
};
const contact = document.querySelector('form.form-card');
if (contact) {
  contact.elements.message.value = sessionStorage.getItem('help-topic') || '';
  sessionStorage.removeItem('help-topic');
  contact.onsubmit = event => {
    event.preventDefault();
    const values = new FormData(contact);
    const body = [values.get('message'), values.get('name'), values.get('email')].join('\n\n');
    location.href = 'mailto:' + contact.dataset.mailto + '?subject=' +
      encodeURIComponent(values.get('topic')) + '&body=' + encodeURIComponent(body);
    contact.querySelector('.form-ok').style.display = 'flex';
  };
}
