"use client";

import { useEffect, useState } from "react";
import { X, ImageIcon } from "lucide-react";
import { api } from "@/lib/api";
import type { RepairPhoto } from "@/lib/types";

interface ProtectedPhotoProps {
  photo: RepairPhoto;
}

export function ProtectedPhoto({ photo }: ProtectedPhotoProps) {
  const [src, setSrc] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lightboxOpen, setLightboxOpen] = useState(false);

  useEffect(() => {
    let active = true;
    let objectUrl: string | null = null;
    api
      .fetchPhotoBlob(photo.download_url)
      .then((url) => {
        if (!active) {
          URL.revokeObjectURL(url);
          return;
        }
        objectUrl = url;
        setSrc(url);
      })
      .catch(() => {
        if (active) setError("Could not load image");
      });

    return () => {
      active = false;
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [photo.download_url]);

  return (
    <>
      <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
        <button
          type="button"
          onClick={() => src && setLightboxOpen(true)}
          className="block w-full bg-slate-100 text-left"
        >
          {src ? (
            <img
              src={src}
              alt={`${photo.photo_type} - ${photo.original_filename}`}
              className="h-44 w-full object-cover transition hover:opacity-95"
            />
          ) : error ? (
            <div className="flex h-44 flex-col items-center justify-center gap-1 text-xs text-red-600">
              <ImageIcon className="h-5 w-5" />
              <span>{error}</span>
            </div>
          ) : (
            <div className="flex h-44 items-center justify-center text-xs text-slate-400">
              Loading photo...
            </div>
          )}
        </button>
        <div className="flex items-center justify-between px-3 py-2 text-xs">
          <span className="truncate font-medium text-slate-700" title={photo.original_filename}>
            {photo.original_filename}
          </span>
          <span className="ml-2 shrink-0 uppercase text-slate-400">
            {photo.photo_type}
          </span>
        </div>
      </div>

      {lightboxOpen && src && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4"
          onClick={() => setLightboxOpen(false)}
        >
          <button
            type="button"
            onClick={() => setLightboxOpen(false)}
            className="absolute right-4 top-4 rounded-full bg-white/10 p-2 text-white hover:bg-white/20"
            aria-label="Close preview"
          >
            <X className="h-6 w-6" />
          </button>
          <img
            src={src}
            alt={photo.original_filename}
            className="max-h-[90vh] max-w-[90vw] rounded-lg object-contain shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          />
        </div>
      )}
    </>
  );
}
