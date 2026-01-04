// === Loader sphérique ===
const canvas = document.getElementById("particle-sphere");
const ctx = canvas.getContext("2d");
canvas.width = 220;
canvas.height = 220;

const particles = [];
const radius = 80;
const numParticles = 300;

for (let i = 0; i < numParticles; i++) {
    const phi = Math.acos(2 * Math.random() - 1);
    const theta = 2 * Math.PI * Math.random();
    const x = radius * Math.sin(phi) * Math.cos(theta);
    const y = radius * Math.sin(phi) * Math.sin(theta);
    const z = radius * Math.cos(phi);
    particles.push({ x, y, z });
}

let angle = 0;

function animateSphere() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.save();
    ctx.translate(canvas.width / 2, canvas.height / 2);
    ctx.fillStyle = "#FFD700";

    for (let p of particles) {
        const rotX = p.x * Math.cos(angle) - p.z * Math.sin(angle);
        const rotZ = p.x * Math.sin(angle) + p.z * Math.cos(angle);
        const scale = 200 / (200 + rotZ);
        const x2d = rotX * scale;
        const y2d = p.y * scale;
        ctx.beginPath();
        ctx.arc(x2d, y2d, 2 * scale, 0, 2 * Math.PI);
        ctx.globalAlpha = Math.max(0.4, scale);
        ctx.fill();
    }
    ctx.restore();
    angle += 0.01;
    requestAnimationFrame(animateSphere);
}
animateSphere();

// Cache le loader une fois chargé
window.addEventListener("load", () => {
    setTimeout(() => {
        document.getElementById("loader").style.opacity = "0";
        setTimeout(() => document.getElementById("loader").style.display = "none", 800);
    }, 1200);
});

// === Fond de particules ===
particlesJS.load('particles-js', '/static/particles.json');

// === Texte IA Typing ===
const typingText = document.querySelector(".typing-text");
const text = "Bonjour, je suis l’assistant IA du Billet de Parrainage...";
let i = 0;

function typeEffect() {
    if (i < text.length) {
        typingText.textContent += text.charAt(i);
        i++;
        setTimeout(typeEffect, 60);
    }
}
setTimeout(typeEffect, 800);

// === Slideshow automatique ===
let slides = document.querySelectorAll(".slide");
let index = 0;
setInterval(() => {
    slides[index].classList.remove("active");
    index = (index + 1) % slides.length;
    slides[index].classList.add("active");
}, 4000);