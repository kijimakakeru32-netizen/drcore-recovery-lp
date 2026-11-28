export function getTrialOffer(schedule, now = Date.now()) {
  return new Date(now).getTime() < Date.parse(schedule.switch_at)
    ? schedule.before
    : schedule.after;
}

export function applyTrialOffer(root, offer) {
  const price = offer.trial_price.toLocaleString('en-US');
  root.querySelectorAll('.campaign-offer-price strong, .cta-fixed__price b').forEach(element => {
    element.textContent = price;
  });
  root.querySelectorAll('.campaign-banner time').forEach(element => {
    element.textContent = offer.deadline_label;
    element.setAttribute('datetime', offer.deadline);
  });
}

if (typeof document !== 'undefined') {
  const configuration = document.getElementById('trial-offer-schedule');
  if (configuration) {
    const schedule = JSON.parse(configuration.textContent);
    const cutoff = Date.parse(schedule.switch_at);
    let timer;

    function refresh() {
      const now = Date.now();
      applyTrialOffer(document, getTrialOffer(schedule, now));
      window.clearTimeout(timer);
      const remaining = cutoff - now;
      if (remaining > 0) {
        timer = window.setTimeout(refresh, Math.min(remaining, 2147483647));
      }
    }

    window.addEventListener('pageshow', refresh);
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') refresh();
    });
    refresh();
  }
}
