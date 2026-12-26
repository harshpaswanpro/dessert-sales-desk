import { play, num } from './case.js'
import { sweets } from './scene.js'
const L = { list: ['Every café in the city, A to Z', 18.2, 8, 127, 3411], near: ['The doors nearest the kitchen', 6.7, 6.7, 4, 4275], street: ['The ten best streets', 11, 10, 47, 5237] }, Q = [['Which plan wins the most orders?', 1, x => `${num(x)} orders`, 'Cafés say yes most often, so the café list wins by far. That is why it looks like the obvious plan.'], ['Which plan gets the most boxes there before eleven?', 2, x => `${num(x)} on time`, 'The café list won 18 orders, but they lie all over the city. One rider reaches 8. The rest melt.'], ['Which plan earns the most each morning?', 4, x => `₹${num(x)}`, 'Sell by the street. Fewer orders than the café list, but nearly all of them arrive.']], KEY = { 1: 'list', 2: 'street', 4: 'street' }
play({
  repo: 'dessert-sales-desk', world: sweets, look: { exposure: .92, bloom: .1, threshold: 1.4, vignette: .3 }, env: .5, bakeAt: [0, 2, 0], first: { plan: 'street', now: true }, replay: 'Send the rider',
  views: { intro: t => t ? [[2.5, 9.5, 12.5], [.2, -3.0, 0], 50] : [[-1.5, 5.4, 9.6], [-2.7, .35, 0], 48], play: t => t ? [[0, 11.5, 10.5], [0, -2.9, 0], 52] : [[0, 7.4, 8.8], [0, -.95, 0], 48], story: t => t ? [[-2, 9.5, 12.5], [0, -3.0, 0], 50] : [[1.2, 5.6, 9.6], [2.9, .2, 0], 48] },
  game(api) {
    let i = 0; const ok = []; api.set({ plan: null })
    const ask = () => { api.dots(3, i, ok); api.html(''); api.say(Q[i][0], i ? 'Pick a plan and watch the rider.' : 'You have two weeks to pitch to 120 shops, then one rider brings the orders every morning from eight to eleven. After eleven the desserts melt.'); api.acts(Object.keys(L).map(k => [L[k][0], () => take(k)]), false) }
    const take = async k => { const q = Q[i], good = KEY[q[1]] === k; ok.push(good); api.acts([]); api.set({ plan: k }); api.say(L[k][0], 'Eight o’clock. The rider leaves.'); await new Promise(r => setTimeout(r, 5400)); if (api.mode !== 'play') return; api.snd[good ? 'good' : 'bad'](); api.dots(3, i, ok); const best = Math.max(...Object.values(L).map(p => p[q[1]])); api.dials(Object.keys(L).map(p => [L[p][0], q[2](L[p][q[1]]), '', L[p][q[1]] / best, p !== KEY[q[1]] && p === k])); api.say(good ? 'Yes' : 'Not this one', q[3]); api.acts([[i === 2 ? 'See the answer' : 'Next question', () => { i++; i < 3 ? ask() : api.story() }, 'go']]) }
    ask()
  },
  steps: [
    ['18 orders', 'and only 8 arrive in time', 'Pitch to every café from A to Z and you win the most orders. But they are 127 km apart in one morning, and the desserts melt at eleven.', { plan: 'list', now: true }],
    ['4 km', 'if you stay close to the kitchen', 'Everything arrives. But there are few buyers next door, so it stays small: 7 orders and ₹4,275 a morning.', { plan: 'near', now: true }],
    ['₹5,237', 'a morning by selling street by street', 'Ten good streets give 11 orders, and 10 arrive in time. That is ₹1,800 more than the café list, with fewer orders.', { plan: 'street' }],
    ['7 of 8', 'times the street plan still won', 'I moved the kitchen and changed my guesses eight ways. It lost once: when all buyers are equally likely to say yes. So that is the first thing to measure.', { plan: 'street', now: true }],
    ['1,253', 'real cafés, restaurants and offices', 'Places and roads come from the map of Hyderabad. How many say yes is my guess. <a href="tool/">Open the real map</a> and plan the streets yourself, with a list for the sales team.', { plan: 'street', now: true }]]
})
