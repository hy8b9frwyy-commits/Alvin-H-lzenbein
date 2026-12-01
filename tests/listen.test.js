// Tests für die DOM-freien Teile des Mithör-Modus. Ausführen: node --test
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { newChannel, parseRelayEvent, worthChecking } from '../js/listen.js';

const relay = (message, event = 'message') => JSON.stringify({ id: 'x', time: 1, event, topic: 'm3c-test', message });

test('neuer Kanal hat das Format m3c-xxxx-xxxx-xxxx und passt zum Add-on', () => {
  const ch = newChannel();
  assert.match(ch, /^m3c-[a-z2-9]{4}-[a-z2-9]{4}-[a-z2-9]{4}$/);
  assert.doesNotMatch(ch.slice(4), /[ilo01]/);
  assert.notEqual(newChannel(), ch);
});

test('neue Karte wird mit Frage und Antwort erkannt', () => {
  const evt = parseRelayEvent(relay(JSON.stringify({ v: 1, t: 'q', id: 4711, q: 'Virchow-Trias?', a: 'Stase …' })));
  assert.deepEqual(evt, { t: 'q', id: 4711, q: 'Virchow-Trias?', a: 'Stase …' });
});

test('Umdrehen und Verbindungstest werden erkannt', () => {
  assert.deepEqual(parseRelayEvent(relay(JSON.stringify({ v: 1, t: 'a', id: 4711 }))), { t: 'a', id: 4711 });
  assert.deepEqual(parseRelayEvent(relay(JSON.stringify({ v: 1, t: 'test' }))), { t: 'test' });
});

test('fremde oder kaputte Nachrichten werden ignoriert', () => {
  assert.equal(parseRelayEvent('kein json'), null);
  assert.equal(parseRelayEvent(relay('', 'keepalive')), null);
  assert.equal(parseRelayEvent(relay('Hallo, nur Text')), null);
  assert.equal(parseRelayEvent(relay(JSON.stringify({ v: 2, t: 'q', id: 1 }))), null);
  assert.equal(parseRelayEvent(relay(JSON.stringify({ v: 1, t: 'x', id: 1 }))), null);
  assert.equal(parseRelayEvent(relay(JSON.stringify({ v: 1, t: 'a' }))), null);
});

test('sehr kurze Aufnahmen werden nicht geprüft', () => {
  assert.equal(worthChecking(400, 50000), false);
  assert.equal(worthChecking(5000, 500), false);
  assert.equal(worthChecking(5000, 40000), true);
});
