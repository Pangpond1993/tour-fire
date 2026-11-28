/* TOUR FIRE — 09 icons: ชุดไอคอนเส้น 1.5px วาดเอง (ไม่ใช้อีโมจิ) */
(function () {
  const P = {
    search: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5"/>',
    heart: '<path d="M12 20.5S4 15.8 4 9.8A4.3 4.3 0 0 1 12 7.6a4.3 4.3 0 0 1 8 2.2c0 6-8 10.7-8 10.7z"/>',
    compare: '<path d="M4 8h15M15 4l4 4-4 4M20 16H5M9 12l-4 4 4 4"/>',
    calendar: '<path d="M4 6h16v14H4zM4 10h16M8 3v5M16 3v5"/>',
    refresh: '<path d="M20 12a8 8 0 1 1-2.6-5.9M20 4v5h-5"/>',
    arrow: '<path d="M4 12h16M14 6l6 6-6 6"/>',
    ext: '<path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/>',
    check: '<path d="M4 12.5l5 5L20 6.5"/>',
    close: '<path d="M5 5l14 14M19 5L5 19"/>',
    filter: '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
    alert: '<path d="M12 4l9 16H3zM12 10v4M12 17v.5"/>',
    clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3 2"/>',
    menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
    theme: '<circle cx="12" cy="12" r="8"/><path d="M12 4v16" /><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor"/>',
    seat: '<path d="M7 4v9a2 2 0 0 0 2 2h8M7 15v5M17 15v5M7 9h5"/>',
    chevron: '<path d="M9 5l7 7-7 7"/>',
    plane: '<path d="M3 13l18-8-6 16-3-7z"/>'
  };
  TF.ic = (n, cls) => `<svg class="ic${cls ? " " + cls : ""}" viewBox="0 0 24 24" aria-hidden="true">${P[n] || ""}</svg>`;
  TF.logoMark = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#D93A12" d="M12.4 1.5c.6 3.8 5.6 5.7 5.6 11.2a6 6 0 0 1-12 0c0-2.4 1.3-4 2.6-5.1.1 1.8.9 2.9 2 3.3-.7-3.2.2-6.5 1.8-9.4z"/><path fill="#fff" d="M12 22a3 3 0 0 1-3-3c0-1.4 1-2.3 1.7-3 .3 1 .8 1.4 1.4 1.5-.2-1.4.2-2.6.9-3.4.2 1.6 2 2.7 2 4.9A3 3 0 0 1 12 22z" opacity=".92"/></svg>';
})();
