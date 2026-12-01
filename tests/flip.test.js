// Tests für die Gestenerkennung der Karteikarten. Ausführen: node --test
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { classifyGesture, swipeThreshold, dragAmount, TAP_SLOP } from '../js/flip.js';

const PHONE = 343; // Kartenbreite auf einem typischen Handy

test('kaum bewegt zählt als Tippen', () => {
  assert.equal(classifyGesture(0, 0, PHONE), 'tap');
  assert.equal(classifyGesture(TAP_SLOP - 1, 0, PHONE), 'tap');
  assert.equal(classifyGesture(5, 5, PHONE), 'tap');
});

test('weit nach rechts ist „gewusst“, nach links „nicht gewusst“', () => {
  assert.equal(classifyGesture(120, 10, PHONE), 'good');
  assert.equal(classifyGesture(-120, -10, PHONE), 'bad');
});

test('zu kurzes Wischen schnappt zurück', () => {
  assert.equal(classifyGesture(40, 0, PHONE), 'none');
  assert.equal(classifyGesture(swipeThreshold(PHONE) - 1, 0, PHONE), 'none');
  assert.equal(classifyGesture(swipeThreshold(PHONE), 0, PHONE), 'good');
});

test('eher senkrechte Bewegung (Scrollen) bewertet nicht', () => {
  assert.equal(classifyGesture(100, 90, PHONE), 'none');
  assert.equal(classifyGesture(0, 200, PHONE), 'none');
});

test('Schwelle: ein Viertel der Breite, aber mindestens 70 px', () => {
  assert.equal(swipeThreshold(343), 86);
  assert.equal(swipeThreshold(200), 70);
  assert.equal(swipeThreshold(560), 140);
});

test('Zugstärke ist auf -1 bis 1 begrenzt', () => {
  assert.equal(dragAmount(0, PHONE), 0);
  assert.equal(dragAmount(43, PHONE), 0.5);
  assert.equal(dragAmount(1000, PHONE), 1);
  assert.equal(dragAmount(-1000, PHONE), -1);
});
