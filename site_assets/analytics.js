// Google Tag Manager, on the real site only, so previews are not counted.
if (location.hostname === 'territory-war.maw-guild.org') {
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { dataLayer.push(arguments); };
  gtag('js', new Date());
  const s = document.createElement('script');
  s.async = true; s.src = 'https://www.googletagmanager.com/gtm.js?id=GTM-PTTSTQCQ';
  document.head.append(s);
}
