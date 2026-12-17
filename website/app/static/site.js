{
  const $ = (id) => document.getElementById(id);
  const script = document.currentScript;

  // Google Analytics, only when the dairy has set an ID in the admin panel
  const ga = script && script.dataset.ga;
  const track = (name, data) => window.gtag && window.gtag('event', name, data);
  if (ga) {
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', ga);
    const s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + ga;
    document.head.append(s);
  }

  // Where this visit started (google, chatgpt.com, an ad...), so the dairy knows what brings enquiries
  let source = '';
  try {
    source = sessionStorage.getItem('source') || '';
    if (!source) {
      const q = new URLSearchParams(location.search);
      const from = document.referrer ? new URL(document.referrer).hostname : '';
      source = [q.get('utm_source'), q.get('utm_campaign')].filter(Boolean).join(' / ') ||
        (q.has('gclid') ? 'Google Ads' : '') || (from && from !== location.hostname ? from : 'Direct');
      sessionStorage.setItem('source', source);
    }
  } catch { /* private window: the enquiry goes without it */ }

  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href^="tel:"], a[href*="wa.me/"]');
    if (!a) return;
    const kind = a.href.startsWith('tel:') ? 'call' : 'whatsapp';
    navigator.sendBeacon('/click/' + kind);
    track('contact', { method: kind });
  });

  // Milk needed per day. Cow milk for 1 kg: khoa about 5.5 L, paneer about 6.5 L, curd about 1 L
  if ($('calc')) {
    const val = (id) => Math.max(0, parseFloat($(id).value) || 0);
    let litres = 0;
    const draw = () => {
      const rows = [['Tea, coffee', val('c-cups') * val('c-ml') / 1000], ['Khoa', val('c-khoa') * 5.5],
        ['Paneer', val('c-paneer') * 6.5], ['Curd', val('c-curd')]];
      const exact = rows.reduce((n, r) => n + r[1], 0);
      litres = Math.ceil(exact);
      $('c-total').textContent = litres.toLocaleString('en-IN') + (litres === 1 ? ' litre' : ' litres');
      const top = Math.max(...rows.map((r) => r[1]), 1);
      $('c-bars').innerHTML = rows.filter((r) => r[1] > 0).map(([n, l]) =>
        `<div class="bar-row"><span>${n}</span><i style="width:${(l / top * 100).toFixed(1)}%"></i><span>${Math.round(l * 10) / 10} L</span></div>`).join('');
    };
    $('calc').addEventListener('input', draw);
    draw();
    $('c-use').addEventListener('click', () => { if (litres) $('f-quantity').value = litres + ' litres'; });
  }

  const form = $('lead');
  if (form) {
    $('f-source').value = source;
    const error = form.querySelector('.error');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const button = form.querySelector('button');
      button.disabled = true;
      button.textContent = 'Sending...';
      error.hidden = true;
      try {
        const r = await fetch('/enquiry', { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } });
        const data = await r.json();
        if (!data.ok) throw new Error(data.error);
        const done = document.createElement('p');
        done.className = 'done';
        done.tabIndex = -1;
        done.textContent = 'Thank you. We have your enquiry and will call you back.';
        form.replaceChildren(done);
        done.focus();
        track('generate_lead');
      } catch (err) {
        error.textContent = err instanceof TypeError || err instanceof SyntaxError || !err.message
          ? 'Could not send. Check your internet, or call or WhatsApp us.' : err.message;
        error.hidden = false;
        button.disabled = false;
        button.textContent = 'Send enquiry';
      }
    });
  }
}
