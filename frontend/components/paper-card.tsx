"use client";

import { useState } from "react";
import { Paper } from "@/lib/types";

interface PaperCardProps {
  paper: Paper;
  isDownloading?: boolean;
  isDownloaded?: boolean;
  onViewDetails: (paper: Paper) => void;
  onFetchPdf: (paper: Paper) => void;
  onAnalyze: (paper: Paper) => void;
}

export function PaperCard({
  paper,
  isDownloading,
  isDownloaded,
  onViewDetails,
  onFetchPdf,
  onAnalyze,
}: PaperCardProps) {
  const [showFull, setShowFull] = useState(false);
  const [copied, setCopied] = useState(false);

  const sourceColors: Record<string, string> = {
    arxiv: "bg-orange-900 text-orange-100",
    crossref: "bg-blue-900 text-blue-100",
    semantic_scholar: "bg-green-900 text-green-100",
  };

  const handleCopyDoi = (doi: string) => {
    navigator.clipboard.writeText(doi);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="border border-gray-700 rounded-lg p-4 bg-gray-900 hover:border-gray-600 transition-colors">
      {/* Header with title and badges */}
      <div className="flex justify-between items-start gap-3 mb-3">
        <h3 className="text-lg font-semibold text-white line-clamp-2 flex-1">
          {paper.title}
        </h3>
        <div className="flex gap-2 flex-shrink-0">
          <span className={`px-2 py-1 rounded text-xs font-medium ${sourceColors[paper.source] || "bg-gray-800"}`}>
            {paper.source === "semantic_scholar" ? "S2" : paper.source.toUpperCase()}
          </span>
          {paper.is_open_access && (
            <span className="px-2 py-1 rounded text-xs bg-green-900 text-green-100 font-medium">
              🔓 OA
            </span>
          )}
        </div>
      </div>

      {/* Authors */}
      <p className="text-sm text-gray-400 mb-2">
        {paper.authors.slice(0, 3).join(", ")}
        {paper.authors.length > 3 && ` +${paper.authors.length - 3}`}
      </p>

      {/* Metadata row */}
      <div className="flex flex-wrap gap-3 text-xs text-gray-500 mb-3">
        {paper.year && <span>{paper.year}</span>}
        {paper.doi && (
          <button
            onClick={() => handleCopyDoi(paper.doi!)}
            className="hover:text-gray-300 flex items-center gap-1"
            title="Copy DOI"
          >
            DOI: {paper.doi.substring(0, 20)}...
            {copied && <span className="text-green-400">✓</span>}
          </button>
        )}
      </div>

      {/* Abstract */}
      {paper.abstract && (
        <div className="mb-3">
          <p className={`text-sm text-gray-300 ${showFull ? "" : "line-clamp-3"}`}>
            {paper.abstract}
          </p>
          {paper.abstract.length > 200 && (
            <button
              onClick={() => setShowFull(!showFull)}
              className="text-xs text-blue-400 hover:text-blue-300"
            >
              {showFull ? "접기" : "더보기"}
            </button>
          )}
        </div>
      )}

      {/* Action buttons */}
      <div className="flex gap-2 flex-wrap">
        <button
          onClick={() => onViewDetails(paper)}
          className="px-3 py-1 text-xs bg-gray-800 text-gray-300 rounded hover:bg-gray-700"
        >
          상세보기
        </button>

        <button
          onClick={() => onFetchPdf(paper)}
          disabled={isDownloading || (isDownloaded && !paper.pdf_url) || (!paper.is_open_access && !paper.pdf_url)}
          className={`px-3 py-1 text-xs rounded ${
            isDownloading
              ? "bg-gray-700 text-gray-400 cursor-not-allowed"
              : isDownloaded
              ? "bg-green-900 text-green-100"
              : "bg-blue-900 text-blue-100 hover:bg-blue-800"
          }`}
          title={!paper.is_open_access && !paper.pdf_url ? "Open Access PDF 없음" : ""}
        >
          {isDownloading ? "다운로드 중..." : isDownloaded ? "✓ 저장됨" : "PDF 가져오기"}
        </button>

        <button
          onClick={() => onAnalyze(paper)}
          disabled={!isDownloaded}
          className={`px-3 py-1 text-xs rounded ${
            isDownloaded
              ? "bg-purple-900 text-purple-100 hover:bg-purple-800"
              : "bg-gray-700 text-gray-400 cursor-not-allowed"
          }`}
        >
          분석
        </button>

        {paper.url && (
          <a
            href={paper.url}
            target="_blank"
            rel="noopener noreferrer"
            className="px-3 py-1 text-xs bg-gray-800 text-gray-300 rounded hover:bg-gray-700"
          >
            원문
          </a>
        )}
      </div>
    </div>
  );
}
