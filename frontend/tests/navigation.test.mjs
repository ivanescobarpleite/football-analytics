import test from "node:test";
import assert from "node:assert/strict";
import { createView, pushView, backView, rootView, updateViewFilters } from "../src/navigation.js";

test("calendar filters and pagination survive match detail and back", () => {
  const start = [createView("calendar")];
  const filters = { season: "2024-25", teamId: "5", status: "played", offset: 60 };
  const filtered = updateViewFilters(start, filters);
  const detail = pushView(filtered, "match", { matchId: 123 });
  assert.equal(detail.at(-1).matchId, 123);
  assert.deepEqual(backView(detail).at(-1).filters, filters);
  assert.equal(start[0].filters.offset, 0);
});

test("nested team and match detail restore historical standings", () => {
  const base = [createView("standings", { filters: { season: "2022-23" } })];
  const team = pushView(base, "teams", { filters: { season: "2022-23", selectedTeam: "9" } });
  const match = pushView(team, "match", { matchId: 42 });
  assert.equal(backView(match).at(-1).filters.selectedTeam, "9");
  assert.deepEqual(backView(backView(match)), base);
});

test("comparison filters are preserved", () => {
  const filters = { season: "2025-26", selectedA: "5", selectedB: "6" };
  const base = [createView("compare", { filters })];
  const detail = pushView(base, "match", { matchId: 87 });
  assert.deepEqual(backView(detail).at(-1).filters, filters);
});

test("main menu navigation resets detail stack", () => {
  const base = [createView("predictions")];
  const detail = pushView(base, "match", { matchId: 87 });
  assert.deepEqual(rootView(detail, "calendar"), [createView("calendar")]);
});

test("back at root is safe, selecting same root preserves filters", () => {
  const root = [createView("teams", { filters: { selectedTeam: "5" } })];
  assert.strictEqual(backView(root), root);
  assert.strictEqual(rootView(root, "teams"), root);
});

test("performance season is preserved on back", () => {
  const base = [createView("performance", { filters: { season: "2025-26" } })];
  assert.deepEqual(backView(pushView(base, "match", { matchId: 18 })), base);
});
