// Tire-net panel. Shows only what the vehicle controller sends (event UsGrapplerStatus, 10 times a second).
// "measured" values are forces and lengths read from the physics beams; nothing is calculated here but units.
angular.module('beamng.apps').directive('usGrapplerTib688', [function () {
  return {
    replace: true,
    restrict: 'EA',
    template: `
<div class="ugn">
  <style>
    .ugn { width:100%; height:100%; box-sizing:border-box; padding:10px 12px; background:rgba(14,16,19,.86); color:#e8eaed; font:13px/1.25 "Overpass","Noto Sans",sans-serif;
           border-left:4px solid #6b7280; display:flex; flex-direction:column; justify-content:space-between; pointer-events:none; overflow:hidden }
    .ugn[data-tone=armed] { border-color:#f2b705 } .ugn[data-tone=live] { border-color:#e5484d } .ugn[data-tone=ok] { border-color:#46a758 } .ugn[data-tone=work] { border-color:#3e93e0 }
    .ugn .top { display:flex; justify-content:space-between; align-items:baseline }
    .ugn .state { font-size:19px; font-weight:700 } .ugn .safe { font-weight:700; letter-spacing:.04em } .ugn .why { color:#ffb4a8; min-height:1.25em; white-space:nowrap; overflow:hidden; text-overflow:ellipsis }
    .ugn .row { display:flex; justify-content:space-between; gap:10px } .ugn .row span:first-child { color:#a5acb5; white-space:nowrap } .ugn .row span:last-child { font-variant-numeric:tabular-nums; text-align:right; white-space:nowrap }
    .ugn .bar { height:5px; background:#333a42; position:relative } .ugn .bar i { position:absolute; left:0; top:0; bottom:0; width:0; background:#d5d9de } .ugn .bar.t i { background:#f2b705 }
  </style>
  <div class="top"><span class="state" data-f="state"></span><span class="safe" data-f="safe"></span></div>
  <div class="why" data-f="why"></div>
  <div class="row"><span>Arms</span><span data-f="arms"></span></div><div class="bar"><i data-b="arms"></i></div>
  <div class="row"><span>Arm extension</span><span data-f="extension"></span></div>
  <div class="row"><span>Net</span><span data-f="net"></span></div>
  <div class="row"><span>Vehicle / rear wheel</span><span data-f="target"></span></div>
  <div class="row"><span>Contact points</span><span data-f="contacts"></span></div>
  <div class="row"><span>Tether out</span><span data-f="payout"></span></div><div class="bar t"><i data-b="payout"></i></div>
  <div class="row"><span>Pull, measured</span><span data-f="tension"></span></div>
  <div class="row"><span>Tether</span><span data-f="tether"></span></div>
</div>`,
    link: function (scope, element) {
      const root = element[0]
      const field = {}, bar = {}
      root.querySelectorAll('[data-f]').forEach(e => { field[e.dataset.f] = e })
      root.querySelectorAll('[data-b]').forEach(e => { bar[e.dataset.b] = e })
      const text = (name, value) => { if (field[name].textContent !== value) field[name].textContent = value }
      const fill = (name, part) => { bar[name].style.width = (Math.max(0, Math.min(1, part || 0)) * 100).toFixed(1) + '%' }
      const kN = n => (n / 1000).toFixed(1) + ' kN'
      const clock = s => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0')
      const TONE = { ARMED: 'armed', DEPLOYING: 'armed', DEPLOYED: 'live', CAPTURE_PENDING: 'live', CAPTURED: 'live', FAULT: 'live', READY: 'ok', RECOVERING: 'work', RELOADING: 'work' }

      function clear () {
        root.dataset.tone = ''
        Object.keys(field).forEach(k => text(k, '\u2013'))
        text('state', 'No tire net'); text('safe', ''); text('why', 'This vehicle has no unit fitted')
        fill('arms', 0); fill('payout', 0)
      }

      function show (s) {
        root.dataset.tone = TONE[s.state] || ''
        text('state', s.label)
        text('safe', s.armed ? 'ARMED' : 'SAFE')
        text('why', s.remaining != null ? 'Time left ' + clock(s.remaining) : (s.reason || ''))
        text('arms', s.motion === 'up' ? 'Up, latched' : s.motion === 'down' ? 'Down' : (s.motion === 'raising' ? 'Lifting ' : 'Dropping ') + Math.round(Math.min(1, s.arm) * 100) + ' %')
        fill('arms', s.arm)
        text('extension', Math.round(s.extension * 100) + ' of ' + Math.round(s.stroke * 100) + ' cm' + (s.extending ? ', moving' : ''))
        text('net', s.net === 'new' ? 'Unused' : s.net === 'check' ? 'Check unit' : 'Used, replace')
        text('target', s.wheel ? s.target + ' / ' + s.wheel + (s.confirmed ? '' : ' (not confirmed)') : '\u2013')
        text('contacts', s.attached > 0 ? s.attached + ' on ' + s.rungs + ' rungs' + (s.confirmed ? ', confirmed' : ', needs ' + s.needed) : '\u2013')
        const used = s.state === 'CAPTURED' || s.net === 'used'
        text('payout', used ? s.payout.toFixed(1) + ' of ' + (s.maxLength - (s.length - s.payout)).toFixed(1) + ' m' : 'Folded')
        fill('payout', used ? s.payout / (s.maxLength - (s.length - s.payout)) : 0)
        text('tension', used ? kN(s.tension) + ', peak ' + kN(s.peak) : '\u2013')
        text('tether', s.integrity === 'intact' ? 'Intact' : s.integrity === 'failed' ? 'Torn' : 'Released')
      }

      clear()
      scope.$on('UsGrapplerStatus', (event, s) => show(s))
      scope.$on('VehicleFocusChanged', clear)
    }
  }
}])
