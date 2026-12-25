const DEFAULT_SEASON = "2026-27";

const DEFAULT_FILTERS = {
  calendar: { season: DEFAULT_SEASON, status: "scheduled", teamId: "", offset: 0 },
  standings: { season: DEFAULT_SEASON },
  teams: { season: DEFAULT_SEASON, selectedTeam: "" },
  compare: { season: DEFAULT_SEASON, selectedA: "", selectedB: "" },
  performance: { season: DEFAULT_SEASON },
};

export function createView(page, options = {}) {
  const { filters, ...props } = options;
  return { page, ...props, filters: { ...DEFAULT_FILTERS[page], ...filters } };
}

export function updateViewFilters(stack, changes) {
  const view = stack.at(-1);
  return [
    ...stack.slice(0, -1),
    { ...view, filters: { ...view.filters, ...changes } },
  ];
}

export function pushView(stack, page, options) {
  return [...stack, createView(page, options)];
}

export function backView(stack) {
  return stack.length > 1 ? stack.slice(0, -1) : stack;
}

export function rootView(stack, page) {
  if (stack.length === 1 && stack[0].page === page) return stack;
  return [createView(page)];
}
