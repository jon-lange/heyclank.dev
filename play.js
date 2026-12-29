const still = matchMedia("(prefers-reduced-motion: reduce)");
const seen = new IntersectionObserver((entries) => {
  for (const { target, isIntersecting } of entries) {
    if (isIntersecting && !still.matches) target.play().catch(() => {});
    else target.pause();
  }
}, { threshold: 0.35 });
document.querySelectorAll("video[data-play]").forEach((video) => seen.observe(video));
