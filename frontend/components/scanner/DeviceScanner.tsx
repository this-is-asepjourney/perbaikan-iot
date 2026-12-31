"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { BrowserMultiFormatReader, type IScannerControls } from "@zxing/browser";
import { Camera, CameraOff, Search, AlertCircle } from "lucide-react";
import { parseScanPayload, type ParsedScanPayload } from "@/lib/scannerParser";

interface DeviceScannerProps {
  onScan: (payload: ParsedScanPayload) => void;
  disabled?: boolean;
}

export function DeviceScanner({ onScan, disabled = false }: DeviceScannerProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const controlsRef = useRef<IScannerControls | null>(null);
  const lastScanRef = useRef<{ value: string; timestamp: number }>({ value: "", timestamp: 0 });

  const [scanning, setScanning] = useState(false);
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState<string>("");
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [manualInput, setManualInput] = useState("");
  const [lastScannedText, setLastScannedText] = useState<string | null>(null);

  const stopCamera = useCallback(() => {
    if (controlsRef.current) {
      try {
        controlsRef.current.stop();
      } catch {
        // Ignore cleanup errors
      }
      controlsRef.current = null;
    }
    setScanning(false);
  }, []);

  useEffect(() => {
    return () => stopCamera();
  }, [stopCamera]);

  const handleDecoded = useCallback(
    (rawText: string) => {
      const cleaned = rawText.trim();
      if (!cleaned) return;
      const now = Date.now();
      // 3-second duplicate scan prevention
      if (lastScanRef.current.value === cleaned && now - lastScanRef.current.timestamp < 3000) {
        return;
      }
      lastScanRef.current = { value: cleaned, timestamp: now };
      setLastScannedText(cleaned);
      onScan(parseScanPayload(cleaned));
      stopCamera();
    },
    [onScan, stopCamera]
  );

  const startCamera = async () => {
    setCameraError(null);
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setCameraError(
        "Camera API is unavailable. On mobile or remote browsers, camera access requires HTTPS (or localhost). Use manual entry below."
      );
      return;
    }

    try {
      const videoDevices = await BrowserMultiFormatReader.listVideoInputDevices();
      setDevices(videoDevices);
      const deviceId =
        selectedDeviceId ||
        videoDevices.find((d) => /back|rear|environment/i.test(d.label))?.deviceId ||
        videoDevices[0]?.deviceId ||
        undefined;

      if (deviceId && !selectedDeviceId) {
        setSelectedDeviceId(deviceId);
      }

      if (!videoRef.current) return;
      setScanning(true);
      const reader = new BrowserMultiFormatReader();
      controlsRef.current = await reader.decodeFromVideoDevice(
        deviceId,
        videoRef.current,
        (result) => {
          if (result) {
            handleDecoded(result.getText());
          }
        }
      );
    } catch (err) {
      stopCamera();
      const message = err instanceof Error ? err.message : "Unable to access camera.";
      if (/permission|denied|notallowed/i.test(message)) {
        setCameraError(
          "Camera permission was denied. Allow camera access in your browser settings or enter MCID / MAC manually."
        );
      } else {
        setCameraError(`Camera error: ${message}`);
      }
    }
  };

  const handleManualSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!manualInput.trim()) return;
    const parsed = parseScanPayload(manualInput);
    setLastScannedText(manualInput.trim());
    onScan(parsed);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        {!scanning ? (
          <button
            type="button"
            disabled={disabled}
            onClick={startCamera}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-700 disabled:opacity-50"
          >
            <Camera className="h-4 w-4" />
            Scan QR / Barcode
          </button>
        ) : (
          <button
            type="button"
            onClick={stopCamera}
            className="inline-flex items-center gap-2 rounded-lg bg-slate-800 px-4 py-2 text-sm font-medium text-white hover:bg-slate-900"
          >
            <CameraOff className="h-4 w-4" />
            Stop Camera
          </button>
        )}

        {devices.length > 1 && (
          <select
            value={selectedDeviceId}
            onChange={(e) => setSelectedDeviceId(e.target.value)}
            disabled={scanning}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700"
          >
            {devices.map((d, idx) => (
              <option key={d.deviceId} value={d.deviceId}>
                {d.label || `Camera ${idx + 1}`}
              </option>
            ))}
          </select>
        )}
      </div>

      {cameraError && (
        <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{cameraError}</span>
        </div>
      )}

      <div className={scanning ? "block" : "hidden"}>
        <div className="relative mx-auto max-w-md overflow-hidden rounded-xl border-2 border-blue-500 bg-black">
          <video ref={videoRef} className="h-64 w-full object-cover" muted playsInline />
          <div className="pointer-events-none absolute inset-0 border-[24px] border-black/30" />
          <p className="absolute bottom-2 left-0 right-0 text-center text-xs font-medium text-white drop-shadow">
            Align QR code or 1D barcode inside the frame
          </p>
        </div>
      </div>

      <form onSubmit={handleManualSubmit} className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={manualInput}
            onChange={(e) => setManualInput(e.target.value)}
            disabled={disabled}
            placeholder="Enter MCID, MAC Address (AA:BB:CC:11:22:33), or paste QR payload"
            className="w-full rounded-lg border border-slate-300 bg-white py-2.5 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
          />
        </div>
        <button
          type="submit"
          disabled={disabled || !manualInput.trim()}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
        >
          Lookup Device
        </button>
      </form>

      {lastScannedText && (
        <p className="text-xs text-slate-500">
          Last input: <code className="rounded bg-slate-100 px-1.5 py-0.5">{lastScannedText}</code>
        </p>
      )}
    </div>
  );
}
