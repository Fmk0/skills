// SPDX-License-Identifier: MIT
export async function fetchUser(id) {
  const res = await fetch(`/api/users/${id}`);
  return res.json();
}
