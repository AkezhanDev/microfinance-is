/** The i18n key of the one-line state on a client's dashboard card (none for active and closed loans). */
export function stateShortKey(status: string): string | null {
  return ["applied", "approved", "rejected"].includes(status) ? `portal.stateShort.${status}` : null;
}
