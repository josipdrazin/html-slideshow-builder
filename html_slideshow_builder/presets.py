AMBIENT_PRESETS = {
	"leaves": """<div class="particles">
	<span style="left: 10%; animation-duration: 9s; animation-delay: 0s;">🍂</span>
	<span style="left: 30%; animation-duration: 12s; animation-delay: -3s;">🍃</span>
	<span style="left: 55%; animation-duration: 8s; animation-delay: -5s;">🍂</span>
	<span style="left: 80%; animation-duration: 11s; animation-delay: -2s;">🍁</span>
</div>
<style>
	.particles { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 9999; }
	.particles span { position: absolute; top: -10%; font-size: 24px; animation: fall linear infinite; }
	@keyframes fall {
		0%   { transform: translateY(0) translateX(0) rotate(0deg); }
		50%  { transform: translateY(55vh) translateX(35px) rotate(180deg); }
		100% { transform: translateY(115vh) translateX(-20px) rotate(360deg); }
	}
</style>""",

	"snow": """<div class="particles"></div><div class="sq-back" aria-hidden="true">
  <svg viewBox="0 0 140 140" width="110" height="110">
	<!-- Tail (wags gently) -->
	<g id="sq-tail">
      <path d="M42 112 C8 95, 8 42, 46 36 C62 34, 66 54, 52 66 C66 66, 70 90, 54 105 Z" fill="#b45309"/>
      <path d="M38 104 C18 88, 18 54, 44 48 C54 47, 56 60, 46 68 C55 69, 57 86, 46 98 Z" fill="#d97706"/>
	</g>

	<!-- Waving Left Arm (pivots at shoulder) -->
	<g id="sq-wave-arm">
      <path d="M84 82 C98 72, 112 58, 116 46 C119 39, 110 35, 105 42 C99 52, 88 64, 78 72 Z" fill="#c2410c"/>
      <!-- Little fingers/paw pad -->
      <circle cx="112" cy="42" r="5.5" fill="#9a3412"/>
	</g>

	<!-- Torso & Belly -->
	<ellipse cx="72" cy="96" rx="22" ry="26" fill="#c2410c"/>
	<ellipse cx="76" cy="99" rx="13" ry="18" fill="#fed7aa"/>

	<!-- Head & Happy Expression -->
	<circle cx="74" cy="64" r="19" fill="#c2410c"/>
	<ellipse cx="60" cy="48" rx="5" ry="9" transform="rotate(-15 60 48)" fill="#9a3412"/>
	<!-- Happy curved eye -->
	<path d="M78 60 Q82 55 86 60" stroke="#111" stroke-width="2.6" stroke-linecap="round" fill="none"/>
	<circle cx="92" cy="66" r="2.6" fill="#451a03"/>
	<!-- Smile -->
	<path d="M84 71 Q88 75 91 71" stroke="#451a03" stroke-width="2" stroke-linecap="round" fill="none"/>

	<!-- Santa Hat -->
	<path d="M57 51 C59 27, 85 23, 96 40 L87 51 Z" fill="#dc2626"/>
	<path d="M94 36 C103 40, 105 51, 99 58" stroke="#dc2626" stroke-width="7.5" stroke-linecap="round" fill="none"/>
	<rect x="54" y="47" width="38" height="7.5" rx="3.75" transform="rotate(6 73 50)" fill="#f8fafc"/>
	<circle cx="99" cy="59" r="5.5" fill="#f8fafc"/>
  </svg>
</div>

<!-- LAYER 2: Gripping Paw (z-index: 3, sits ON TOP of the stage edge) -->
<div class="sq-front" aria-hidden="true">
  <svg viewBox="0 0 140 140" width="110" height="110">
	<!-- Paw wrapping over the stage corner -->
	<ellipse cx="88" cy="92" rx="8.5" ry="5.5" transform="rotate(-22 88 92)" fill="#9a3412"/>
	<circle cx="93" cy="89" r="2.2" fill="#7c2d12"/>
	<circle cx="95" cy="92" r="2.2" fill="#7c2d12"/>
	<circle cx="93" cy="95" r="2.2" fill="#7c2d12"/>
  </svg>
</div>
<style>
	.particles { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 9999; }
	.particles span {
		position: absolute; top: -15%; color: #fff; line-height: 1.8;
		text-shadow: 0 0 8px rgba(255, 255, 255, 0.7);
		animation: fall linear infinite;
	}
	.particles span i { display: block; font-style: normal; transform: translateX(12px) scale(0.75); opacity: 0.65; }
	@keyframes fall {
		0%   { transform: translateY(0) translateX(0) rotate(0deg); }
		50%  { transform: translateY(58vh) translateX(30px) rotate(180deg); }
		100% { transform: translateY(120vh) translateX(-20px) rotate(360deg); }
	}
	.sq-back, .sq-front {
	position: fixed;
	top: 0;
	left: 0;
	width: 110px;
	height: 110px;
	pointer-events: none;
	transform-origin: bottom right;
	animation: sq-peek 10s ease-in-out infinite;
  }

  .sq-back  { z-index: 1; } /* Behind stage (z-index: 2) */
  .sq-front { z-index: 3; } /* In front of stage edge */

  #sq-wave-arm {
	transform-box: fill-box;
	transform-origin: 15% 85%; /* Shoulder joint */
	animation: sq-wave 0.45s ease-in-out infinite alternate;
  }

  #sq-tail {
	transform-box: fill-box;
	transform-origin: 80% 90%; /* Base of tail */
	animation: sq-tail-wag 1.4s ease-in-out infinite alternate;
  }

  @keyframes sq-wave {
	from { transform: rotate(-14deg); }
	to   { transform: rotate(22deg); }
  }

  @keyframes sq-tail-wag {
	from { transform: rotate(-5deg); }
	to   { transform: rotate(6deg); }
  }

  @keyframes sq-peek {
	0%, 50%, 100% {
      transform: translate(-36px, -42px) rotate(-18deg);
      opacity: 1;
	}
	60%, 92% {
      transform: translate(22px, 22px) rotate(-32deg);
      opacity: 0;
	}
  }


</style>
<script>
	const flakes = ['❄\\uFE0E', '❅', '❆'];
	document.querySelector('.particles').innerHTML = Array.from({ length: 30 }, () => {
		const g = flakes[Math.floor(Math.random() * flakes.length)];
		const left = (Math.random() * 100).toFixed(1);
		const size = (12 + Math.random() * 16).toFixed(0);
		const dur = (7 + Math.random() * 10).toFixed(1);
		const delay = (-Math.random() * 15).toFixed(1);
		const opacity = (0.4 + Math.random() * 0.6).toFixed(2);
		return `<span style="left:${left}%;font-size:${size}px;opacity:${opacity};animation-duration:${dur}s;animation-delay:${delay}s">${g}<i>${g}</i></span>`;
	}).join('');
	const sqParts = document.querySelectorAll('.sq-back, .sq-front');
	const pinSquirrel = () => {
		if (!sqParts.length) return;
		const host = ['#split-slide', '#text-slide', '#slide', '#stage']
			.map(sel => document.querySelector(sel))
			.find(el => el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().width > 200);
		if (host) {
			if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
			host.style.zIndex = '2';
			const r = host.getBoundingClientRect();
			sqParts.forEach(el => {
				el.style.left = `${r.left-20}px`;
				el.style.top = `${r.top-20}px`;
			});
		}
	};

	pinSquirrel();
	window.addEventListener('resize', pinSquirrel);
	new MutationObserver(pinSquirrel).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['style', 'class'] });


</script>""",
	"starfield": """<div class="particles"></div>
<style>
	.particles { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 1; }
	.particles span {
		position: absolute; border-radius: 50%; background: #ffffff;
		animation: twinkle ease-in-out infinite alternate;
	}
	@keyframes twinkle {
		0%   { opacity: 0.12; transform: scale(0.8); }
		100% { opacity: 0.85; transform: scale(1.2); }
	}
</style>
<script>
	document.querySelector('.particles').innerHTML = Array.from({ length: 55 }, () => {
		const left = (Math.random() * 100).toFixed(1);
		const top = (Math.random() * 100).toFixed(1);
		const size = (1 + Math.random() * 2.2).toFixed(1);
		const dur = (1.8 + Math.random() * 3.2).toFixed(1);
		const delay = (-Math.random() * 4).toFixed(1);
		return `<span style="left:${left}%;top:${top}%;width:${size}px;height:${size}px;animation-duration:${dur}s;animation-delay:${delay}s"></span>`;
	}).join('');
</script>""",

	"confetti": """<div class="particles"></div>
<style>
	.particles { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 9999; }
	.particles span {
		position: absolute; top: -8%; width: 8px; height: 14px; border-radius: 2px;
		animation: confetti-fall linear infinite;
	}
	@keyframes confetti-fall {
		0%   { transform: translateY(0) translateX(0) rotateZ(0deg) rotateY(0deg); }
		50%  { transform: translateY(55vh) translateX(28px) rotateZ(180deg) rotateY(180deg); }
		100% { transform: translateY(115vh) translateX(-22px) rotateZ(360deg) rotateY(360deg); }
	}
</style>
<script>
	const colors = ['#4fc3f7', '#4ade80', '#facc15', '#f472b6', '#a78bfa', '#fb923c'];
	document.querySelector('.particles').innerHTML = Array.from({ length: 36 }, () => {
		const c = colors[Math.floor(Math.random() * colors.length)];
		const left = (Math.random() * 100).toFixed(1);
		const dur = (5 + Math.random() * 6).toFixed(1);
		const delay = (-Math.random() * 10).toFixed(1);
		return `<span style="left:${left}%;background:${c};animation-duration:${dur}s;animation-delay:${delay}s"></span>`;
	}).join('');
</script>""",

}