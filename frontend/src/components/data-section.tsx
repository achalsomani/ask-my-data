"use client";

import { useRef, useState } from "react";
import { Card } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button";
import { FilterChip } from "@/components/ui/filter-chip";

export type TableData = {
  columns: string[];
  rows: (string | number | boolean | null)[][];
};

const MAX_FILE_BYTES = 10 * 1024 * 1024; // 10MB
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function isSupportedFile(file: File): boolean {
  const name = file.name.toLowerCase();
  return name.endsWith(".parquet") || name.endsWith(".csv");
}

export function DataSection({
  onUploaded,
  table: externalTable,
  activeSql,
  onClearSql,
}: {
  onUploaded?: (sessionId: string, table: TableData) => void;
  table?: TableData | null;
  activeSql?: string | null;
  onClearSql?: () => void;
}) {
  const [table, setTable] = useState<TableData | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  async function handleFiles(files: FileList | null) {
    setError(null);
    if (!files || files.length === 0) return;
    const file = files[0];

    if (!isSupportedFile(file)) {
      setError("Unsupported file. Please upload a .parquet or .csv file.");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setError("File too large. Max allowed size is 10MB.");
      return;
    }
    const body = new FormData();
    body.append("file", file);
    setIsUploading(true);
    try {
      const res = await fetch(`${API_BASE}/api/upload`, { method: "POST", body });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `Upload failed with ${res.status}`);
      }
      const json = (await res.json()) as {
        session_id: string;
        columns: string[];
        rows: any[][];
      };
      const nextTable = { columns: json.columns, rows: json.rows } as TableData;
      setSessionId(json.session_id);
      setTable(nextTable);
      onUploaded?.(json.session_id, nextTable);
    } catch (e: any) {
      setError(String(e.message || e));
    } finally {
      setIsUploading(false);
    }
  }

  function openFilePicker() {
    inputRef.current?.click();
  }

  const tableToShow = externalTable ?? table;

  return (
    <Card className="min-h-[24rem] p-4">
      <div className="mb-2 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h2 className="text-lg font-semibold">
            Data{tableToShow ? ` — ${tableToShow.rows.length} rows` : ""}
          </h2>
          {activeSql ? (
            <FilterChip sql={activeSql} onClear={onClearSql || (() => {})} />
          ) : null}
        </div>
        {tableToShow && (
          <Button variant="secondary" onClick={openFilePicker} disabled={isUploading}>
            {isUploading ? "Uploading..." : "Upload new data"}
          </Button>
        )}
      </div>
      <Separator className="mb-4" />
      <input
        ref={inputRef}
        type="file"
        accept=".parquet,.csv"
        className="hidden"
        onChange={(e) => handleFiles(e.currentTarget.files)}
      />
      {!tableToShow ? (
        <div className="flex h-[24rem] flex-col items-center justify-center gap-3 rounded border border-dashed p-6 text-center">
          <p className="text-sm text-muted-foreground">
            No data loaded. Upload a .parquet or .csv file to view.
          </p>
          <Button onClick={openFilePicker} disabled={isUploading}>
            {isUploading ? "Uploading..." : "Upload data"}
          </Button>
        </div>
      ) : (
        <div className="h-[28rem] overflow-auto rounded border">
          <table className="w-full table-auto text-sm">
            <thead className="sticky top-0 z-10 bg-background shadow-sm">
              <tr>
                {tableToShow.columns.map((c) => (
                  <th key={c} className="px-3 py-2 text-left font-medium">
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tableToShow.rows.map((row, i) => (
                <tr key={i} className="even:bg-muted/20">
                  {row.map((cell, j) => (
                    <td key={j} className="px-3 py-2">
                      {cell as any}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {error && (
        <p className="mt-3 text-sm text-destructive" role="alert">
          {error}
        </p>
      )}
    </Card>
  );
}
