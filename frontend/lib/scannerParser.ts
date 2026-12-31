export interface ParsedScanPayload {
  raw: string;
  mcid?: string;
  mac_address?: string;
}

const MAC_HEX_ONLY = /^[0-9A-Fa-f]{12}$/;

export function normalizeMacAddress(input: string): string | null {
  const cleaned = input.trim().replace(/[:\-.]/g, "").toUpperCase();
  if (!MAC_HEX_ONLY.test(cleaned)) {
    return null;
  }
  return cleaned.match(/.{2}/g)?.join(":") ?? null;
}

/**
 * Parses QR / 1D barcode payloads as described in Blueprint Section 9:
 * - Key-value lines:
 *     MCID=MCID001
 *     MAC=AA:BB:CC:11:22:33
 * - JSON object: {"mcid": "...", "mac_address": "..."}
 * - Raw MAC address
 * - Raw MCID / 1D barcode string
 */
export function parseScanPayload(rawInput: string): ParsedScanPayload {
  const raw = rawInput.trim();
  if (!raw) {
    return { raw: "" };
  }

  // Try JSON payload first
  if (raw.startsWith("{") && raw.endsWith("}")) {
    try {
      const obj = JSON.parse(raw) as Record<string, unknown>;
      const mcid = typeof obj.mcid === "string" ? obj.mcid.trim().toUpperCase() : undefined;
      const macRaw =
        typeof obj.mac_address === "string"
          ? obj.mac_address
          : typeof obj.mac === "string"
            ? obj.mac
            : undefined;
      const mac_address = macRaw ? normalizeMacAddress(macRaw) ?? undefined : undefined;
      if (mcid || mac_address) {
        return { raw, mcid: mcid || undefined, mac_address };
      }
    } catch {
      // Fall through to other formats
    }
  }

  // Try key=value lines (separated by newline, semicolon, comma, or pipe)
  if (raw.includes("=")) {
    const tokens = raw.split(/[\r\n;,|]+/);
    let mcid: string | undefined;
    let mac_address: string | undefined;

    for (const token of tokens) {
      const eqIdx = token.indexOf("=");
      if (eqIdx === -1) continue;
      const key = token.slice(0, eqIdx).trim().toUpperCase();
      const val = token.slice(eqIdx + 1).trim();
      if (!val) continue;

      if (key === "MCID") {
        mcid = val.toUpperCase();
      } else if (key === "MAC" || key === "MAC_ADDRESS" || key === "MACADDR") {
        mac_address = normalizeMacAddress(val) ?? val.toUpperCase();
      }
    }

    if (mcid || mac_address) {
      return { raw, mcid, mac_address };
    }
  }

  // Raw MAC address check
  const normalizedMac = normalizeMacAddress(raw);
  if (normalizedMac) {
    return { raw, mac_address: normalizedMac };
  }

  // Default: treat as MCID
  return { raw, mcid: raw.toUpperCase() };
}
