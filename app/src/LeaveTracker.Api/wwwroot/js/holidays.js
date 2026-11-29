// Public holidays (LT-006): the "Upcoming public holidays" card on the employee page.
// The API decides what is upcoming; this page only shows it. Names are set with textContent, so they can never inject markup.

import { api, ApiError, NETWORK_MESSAGE } from './api.js';
import { formatDayWithWeekday } from './format.js';

const el = (id) => document.getElementById(id);

/** "Fri 25 Dec 2026 – Christmas Day" */
export function holidayText(holiday) {
  return `${formatDayWithWeekday(holiday.date)} – ${holiday.name}`;
}

/**
 * Fills the employee page's "Upcoming public holidays" card. Works before anyone has picked who they are (spec Q13).
 * Expects #holiday-list, #no-holidays and #holidays-error on the page.
 */
export async function showUpcoming() {
  const list = el('holiday-list');
  const none = el('no-holidays');
  const error = el('holidays-error');

  try {
    const holidays = await api('/api/holidays/upcoming');
    list.replaceChildren(
      ...holidays.map((h) => {
        const item = document.createElement('li');
        item.textContent = holidayText(h);
        return item;
      }),
    );
    list.hidden = holidays.length === 0;
    none.hidden = holidays.length !== 0;
    error.hidden = true;
  } catch (e) {
    list.hidden = true;
    none.hidden = true;
    error.textContent = `The public holidays could not be loaded. ${e instanceof ApiError ? e.message : NETWORK_MESSAGE}`;
    error.hidden = false;
  }
}
