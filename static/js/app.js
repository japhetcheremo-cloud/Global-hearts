document.addEventListener('DOMContentLoaded', () => {
  // Mobile drawer toggle
  const openBtn = document.getElementById('mobile-menu-open');
  const closeBtn = document.getElementById('mobile-menu-close');
  const backdrop = document.getElementById('mobile-drawer-backdrop');
  const drawer = document.getElementById('mobile-drawer');

  function toggleMenu(show) {
    if (!drawer || !backdrop) return;
    drawer.classList.toggle('open', show);
    backdrop.classList.toggle('open', show);
    document.body.style.overflow = show ? 'hidden' : '';
  }

  if (openBtn) openBtn.addEventListener('click', () => toggleMenu(true));
  if (closeBtn) closeBtn.addEventListener('click', () => toggleMenu(false));
  if (backdrop) backdrop.addEventListener('click', () => toggleMenu(false));

  // Pricing country switcher on /pricing/ and membership checkout
  const countrySelect = document.getElementById('country-pricing-select');
  if (countrySelect) {
    const priceDisplay = document.getElementById('country-price-display');
    const durationDisplay = document.getElementById('country-duration-display');
    const instructionsDisplay = document.getElementById('country-instructions-display');
    const tillBox = document.getElementById('kenya-till-box');
    const intlBox = document.getElementById('intl-support-box');

    const updatePricingCard = () => {
      const opt = countrySelect.options[countrySelect.selectedIndex];
      if (!opt) return;
      if (priceDisplay) priceDisplay.textContent = opt.dataset.formatted || '';
      if (durationDisplay) durationDisplay.textContent = `for ${opt.dataset.duration || '30'} days`;
      if (instructionsDisplay) instructionsDisplay.textContent = opt.dataset.instructions || '';
      const isKenya = opt.dataset.kenya === 'true';
      if (tillBox) tillBox.style.display = isKenya ? 'block' : 'none';
      if (intlBox) intlBox.style.display = isKenya ? 'none' : 'block';
    };

    countrySelect.addEventListener('change', updatePricingCard);
    updatePricingCard();
  }

  // Auto-scroll chat history to bottom
  const chatBox = document.getElementById('chat-messages-scroll');
  if (chatBox) {
    chatBox.scrollTop = chatBox.scrollHeight;
  }
});
