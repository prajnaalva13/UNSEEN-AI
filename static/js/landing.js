const canvas = document.getElementById("energy-orb");
const ctx = canvas.getContext("2d");

const reducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
);

let width = 0;
let height = 0;
let animationFrame = null;

function resize() {
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    width = rect.width;
    height = rect.height;

    canvas.width = width * dpr;
    canvas.height = height * dpr;

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    if (reducedMotion.matches) {
        draw(0);
    }
}

function draw(time) {
    ctx.clearRect(0, 0, width, height);

    const cx = width / 2;
    const cy = height / 2 - 8;
    const radius = Math.min(width * 0.31, height * 0.35);
    const t = time * 0.00035;

    const halo = ctx.createRadialGradient(
        cx, cy, radius * 0.2,
        cx, cy, radius * 1.6
    );

    halo.addColorStop(0, "rgba(139,92,246,0.13)");
    halo.addColorStop(0.6, "rgba(147,51,234,0.08)");
    halo.addColorStop(1, "rgba(147,51,234,0)");

    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, width, height);

    ctx.globalCompositeOperation = "lighter";

    for (let i = 0; i < 38; i++) {
        const rotation = i * Math.PI / 38 + t * 0.18;
        const flatten = 0.18 + 0.82 * Math.abs(Math.sin(i * 1.71));

        ctx.beginPath();

        for (let j = 0; j <= 240; j++) {
            const a = j / 240 * Math.PI * 2;

            const wave =
                Math.sin(a * 7 + i * 0.4 + t) * 5 +
                Math.cos(a * 11 - t + i) * 3;

            const r = radius + wave;

            const x = r * Math.cos(a);
            const y = r * Math.sin(a) * flatten;

            const px =
                cx + x * Math.cos(rotation) - y * Math.sin(rotation);

            const py =
                cy + x * Math.sin(rotation) + y * Math.cos(rotation);

            if (j === 0) {
                ctx.moveTo(px, py);
            } else {
                ctx.lineTo(px, py);
            }
        }

        ctx.closePath();

        const gradient = ctx.createLinearGradient(
            cx - radius, cy + radius,
            cx + radius, cy - radius
        );

        gradient.addColorStop(0, "rgba(236,72,255,0.38)");
        gradient.addColorStop(0.5, "rgba(139,92,246,0.42)");
        gradient.addColorStop(1, "rgba(129,160,255,0.42)");

        ctx.strokeStyle = gradient;
        ctx.lineWidth = 0.8;
        ctx.shadowBlur = 10;
        ctx.shadowColor = "#a855f7";
        ctx.stroke();
    }

    ctx.shadowBlur = 0;

    for (let i = 0; i < 65; i++) {
        const a = i * 2.39996 + t * 0.2;
        const r = radius * (1.05 + (i % 9) / 15);

        const x = cx + Math.cos(a) * r;
        const y = cy + Math.sin(a) * r * 0.75;

        ctx.beginPath();
        ctx.arc(x, y, i % 5 === 0 ? 1.5 : 0.65, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(196,132,252,0.45)";
        ctx.fill();
    }

    ctx.globalCompositeOperation = "source-over";
}

function animate(time) {
    draw(time);
    animationFrame = requestAnimationFrame(animate);
}

function updateAnimation() {
    if (animationFrame !== null) {
        cancelAnimationFrame(animationFrame);
        animationFrame = null;
    }

    if (reducedMotion.matches) {
        draw(0);
    } else {
        animationFrame = requestAnimationFrame(animate);
    }
}

window.addEventListener("resize", resize);
reducedMotion.addEventListener("change", updateAnimation);

resize();
updateAnimation();
