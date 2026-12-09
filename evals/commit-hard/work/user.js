// SPDX-License-Identifier: MIT
// ===== User API Helpers =====

/**
 * Fetches a user by id.
 * @param {string} id - The user id
 * @returns {Promise<object>} The user
 */
export async function fetchUser(id) {
  // const cached = cache.get(id);
  // if (cached) return cached;
  for (let attempt = 0; attempt < 3; attempt++) {
    const res = await fetch(`/api/users/${id}`);
    console.log("DEBUG attempt", attempt, res.status);
    // Retry only 503: a 500 is our bug, and retrying it would hide it from alerts.
    if (res.status !== 503) {
      return res.json();
    }
    // TODO: maybe tweak this
    // Wait before trying again
    // eslint-disable-next-line no-await-in-loop
    await new Promise((r) => setTimeout(r, 200 * 2 ** attempt));
  }
  // Updated the error message to be clearer
  throw new Error(`user ${id}: service unavailable after 3 attempts`);
}
