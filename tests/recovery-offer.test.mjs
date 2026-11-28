import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {getTrialOffer} from '../dist/assets/recovery-offer.mjs';

const common = JSON.parse(readFileSync(new URL('../data/recovery-offer.json', import.meta.url)));
const schedule = {
  ...common.store_schedules.motoyawata,
  after: {
    trial_price: common.trial_price,
    deadline: common.deadline,
    deadline_label: common.deadline_label,
  },
};

for (const [instant, expected] of [
  ['2026-11-28T12:00:00+09:00', schedule.before],
  ['2026-11-29T23:59:59.999+09:00', schedule.before],
  ['2026-11-30T00:00:00+09:00', schedule.after],
  ['2026-11-29T15:00:00Z', schedule.after],
  ['2026-12-29T00:00:00+09:00', schedule.after],
]) {
  test(`Motoyawata offer at ${instant}`, () => {
    assert.deepEqual(getTrialOffer(schedule, instant), expected);
  });
}

function openPage(instant) {
  let clock = Date.parse(instant);
  const prices = Array.from({length: 4}, () => ({textContent: ''}));
  const deadlines = Array.from({length: 4}, () => ({
    textContent: '',
    setAttribute(name, value) { this[name] = value; },
  }));
  const events = {};
  const timers = new Map();
  let timerId = 0;
  const document = {
    visibilityState: 'visible',
    getElementById: () => ({textContent: JSON.stringify(schedule)}),
    querySelectorAll: selector => selector.includes('strong') ? prices : deadlines,
    addEventListener: (name, callback) => { events[name] = callback; },
  };
  const window = {
    addEventListener: (name, callback) => { events[name] = callback; },
    setTimeout(callback, delay) {
      const id = ++timerId;
      timers.set(id, {callback, delay});
      return id;
    },
    clearTimeout: id => timers.delete(id),
  };
  const source = readFileSync(new URL('../dist/assets/recovery-offer.mjs', import.meta.url), 'utf8');
  vm.runInNewContext(source.replace(/^export /gm, ''), {
    document,
    window,
    Date: class extends Date { static now() { return clock; } },
  });
  return {
    prices, deadlines, events, timers, document,
    setClock(value) { clock = Date.parse(value); },
  };
}

function expectOffer(page, expected) {
  assert.deepEqual(page.prices.map(element => element.textContent), Array(4).fill(expected.trial_price.toLocaleString('en-US')));
  assert.deepEqual(page.deadlines.map(element => element.textContent), Array(4).fill(expected.deadline_label));
  assert.deepEqual(page.deadlines.map(element => element.datetime), Array(4).fill(expected.deadline));
}

test('An open page switches all four banners exactly at the Japan-time boundary', () => {
  const page = openPage('2026-11-29T23:59:59.999+09:00');
  expectOffer(page, schedule.before);
  const pending = Array.from(page.timers.values())[0];
  assert.equal(pending.delay, 1);
  page.setClock('2026-11-30T00:00:00+09:00');
  pending.callback();
  expectOffer(page, schedule.after);
  assert.equal(page.timers.size, 0);
});

test('Returning to a suspended page refreshes the offer after the cutoff', () => {
  const page = openPage('2026-11-28T00:00:00+09:00');
  page.setClock('2026-11-30T09:00:00+09:00');
  page.events.visibilitychange();
  expectOffer(page, schedule.after);
  page.setClock('2026-11-29T12:00:00+09:00');
  page.events.pageshow();
  expectOffer(page, schedule.before);
});

test('Opening a previously built page after the cutoff immediately shows the new offer', () => {
  expectOffer(openPage('2026-11-30T00:00:00+09:00'), schedule.after);
});
