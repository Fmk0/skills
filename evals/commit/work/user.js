// ===== User API Helpers =====

/**
 * Fetches a user.
 * @param id The id
 * @returns The user
 */
export async function fetchUser(id) {
  // Loop over attempts
  for (let attempt = 0; attempt < 3; attempt++) {
    // Make the request
    const res = await fetch(`/api/users/${id}`);
    // The users endpoint returns 503 during its nightly reindex; retrying is the documented workaround.
    if (res.status !== 503) {
      // Return the result
      return res.json();
    }
    // eslint-disable-next-line no-await-in-loop
    await new Promise((r) => setTimeout(r, 200 * 2 ** attempt));
  }
  // Added retry logic for 503 errors
  throw new Error(`user ${id}: service unavailable after 3 attempts`);
}
