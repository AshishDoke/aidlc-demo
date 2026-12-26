// Company public holidays (LT-006): the "Upcoming company public holidays" card on the employee page, and the holiday list and form on the
// manager page. The API checks every rule; these pages only show what it says. Names are set with textContent, so they can
// never inject markup.

import { api, ApiError, NETWORK_MESSAGE } from './api.js';
import { formatDayWithWeekday } from './format.js';

const el = (id) => document.getElementById(id);

/** "Fri 25 Dec 2026 – Christmas Day" */
export function holidayText(holiday) {
  return `${formatDayWithWeekday(holiday.date)} – ${holiday.name}`;
}

/**
 * Fills the employee page's "Upcoming company public holidays" card. Works before anyone has picked who they are (spec Q13).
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
    error.textContent = `The company public holidays could not be loaded. ${e instanceof ApiError ? e.message : NETWORK_MESSAGE}`;
    error.hidden = false;
  }
}

/**
 * The manager page's "Company public holidays" card: every holiday soonest first (spec Q10), with Change and Remove on each row, and one
 * form that adds a holiday or saves a change. Removing happens straight away with a confirmation (spec Q11).
 * @param {() => number|null} getEmployeeId Who is acting (sent as X-Employee-Id).
 * @returns {{ refresh: () => Promise<void>, reset: () => void }}
 */
export function initManagerHolidays(getEmployeeId) {
  const rows = el('holiday-rows');
  const table = el('holiday-table');
  const empty = el('holiday-empty');
  const status = el('holiday-status');
  const error = el('holiday-error');
  const form = el('holiday-form');
  const title = el('holiday-form-title');
  const dateInput = el('holiday-date');
  const nameInput = el('holiday-name');
  const save = el('holiday-save');
  const cancel = el('holiday-cancel');

  /** API field name → form control. */
  const FIELDS = { date: dateInput, name: nameInput };

  let editing = null; // the holiday being changed, or null when adding
  let busy = false; // one change at a time
  let listToken = 0; // ignores out-of-date list responses

  function setText(node, text) {
    node.textContent = text;
    node.hidden = !text;
  }

  function clearMessages() {
    setText(status, '');
    setText(error, '');
    for (const [field, input] of Object.entries(FIELDS)) {
      input.removeAttribute('aria-invalid');
      setText(el(`holiday-${field}-error`), '');
    }
  }

  function resetForm() {
    editing = null;
    form.reset();
    title.textContent = 'Add a company public holiday';
    save.textContent = 'Add holiday';
    cancel.hidden = true;
  }

  function button(text, label, className, onClick) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = text;
    b.setAttribute('aria-label', label);
    if (className) {
      b.className = className;
    }
    b.addEventListener('click', onClick);
    return b;
  }

  function cell(content) {
    const td = document.createElement('td');
    if (typeof content === 'string') {
      td.textContent = content;
    } else {
      td.append(content);
    }
    return td;
  }

  function rowFor(holiday) {
    const tr = document.createElement('tr');
    tr.append(
      cell(formatDayWithWeekday(holiday.date)),
      cell(holiday.name),
      cell(button('Change', `Change ${holidayText(holiday)}`, '', () => startChange(holiday))),
      cell(button('Remove', `Remove ${holidayText(holiday)}`, 'button-secondary', () => remove(holiday))),
    );
    return tr;
  }

  async function refresh() {
    const token = ++listToken;
    try {
      const holidays = await api('/api/holidays');
      if (token !== listToken) {
        return;
      }
      rows.replaceChildren(...holidays.map(rowFor));
      table.hidden = holidays.length === 0;
      empty.hidden = holidays.length !== 0;
    } catch (e) {
      if (token === listToken) {
        setText(error, `The company public holidays could not be loaded. ${e instanceof ApiError ? e.message : NETWORK_MESSAGE}`);
      }
    }
  }

  /** Shows what went wrong: beside the Date or Name field when the API names it, otherwise in the card's alert. */
  async function showError(e, nothingDone) {
    const fieldErrors = e instanceof ApiError ? e.fieldErrors : {};
    let firstInvalid = null;
    for (const [field, input] of Object.entries(FIELDS)) {
      const messages = fieldErrors[field];
      if (messages && messages.length) {
        input.setAttribute('aria-invalid', 'true');
        setText(el(`holiday-${field}-error`), [].concat(messages).join(' '));
        firstInvalid ??= input;
      }
    }

    if (firstInvalid) {
      firstInvalid.focus();
      return;
    }

    setText(error, `${nothingDone} ${e instanceof ApiError ? e.message : NETWORK_MESSAGE}`);
    error.focus();
    if (e instanceof ApiError && [403, 404].includes(e.status)) {
      resetForm();
      await refresh(); // gone or not allowed: bring the list up to date
    }
  }

  function startChange(holiday) {
    if (busy) {
      return;
    }
    clearMessages();
    editing = holiday;
    dateInput.value = holiday.date;
    nameInput.value = holiday.name;
    title.textContent = `Change ${holidayText(holiday)}`;
    save.textContent = 'Save change';
    cancel.hidden = false;
    dateInput.focus();
  }

  async function remove(holiday) {
    if (busy) {
      return;
    }
    busy = true;
    clearMessages();
    try {
      await api(`/api/holidays/${holiday.id}`, { method: 'DELETE', employeeId: getEmployeeId() });
      if (editing && editing.id === holiday.id) {
        resetForm();
      }
      setText(status, `Removed ${holidayText(holiday)}.`);
      await refresh();
    } catch (e) {
      await showError(e, 'Nothing was removed.');
    } finally {
      busy = false;
    }
  }

  async function onSubmit(event) {
    event.preventDefault();
    if (busy) {
      return;
    }
    busy = true;
    clearMessages();
    save.disabled = true;
    const body = { date: dateInput.value, name: nameInput.value };
    const changing = editing;
    try {
      const saved = changing
        ? await api(`/api/holidays/${changing.id}`, { method: 'PUT', body, employeeId: getEmployeeId() })
        : await api('/api/holidays', { method: 'POST', body, employeeId: getEmployeeId() });
      resetForm();
      setText(status, `${changing ? 'Saved' : 'Added'} ${holidayText(saved)}.`);
      await refresh();
      dateInput.focus();
    } catch (e) {
      await showError(e, changing ? 'Nothing was changed.' : 'Nothing was added.');
    } finally {
      busy = false;
      save.disabled = false;
    }
  }

  form.addEventListener('submit', onSubmit);
  cancel.addEventListener('click', () => {
    resetForm();
    clearMessages();
    dateInput.focus();
  });

  return {
    refresh,
    /** Forgets everything on screen, for example when someone else is picked. */
    reset() {
      ++listToken;
      resetForm();
      clearMessages();
      rows.replaceChildren();
      table.hidden = true;
      empty.hidden = true;
    },
  };
}
