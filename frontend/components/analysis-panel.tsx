"use client";

import { useState } from "react";
import Markdown from "react-markdown";
import { Paper, StoredPaper, PRESET_QUESTIONS } from "@/lib/types";
import { extractText, analyzePaper } from "@/lib/mcp-client";

interface AnalysisPanelProps {
  paper: Paper | null;
  storedPaper?: StoredPaper;
  onClose: () => void;
}

export function AnalysisPanel({ paper, storedPaper, onClose }: AnalysisPanelProps) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!paper) return null;

  const canAnalyze = storedPaper;

  const handleAnalyze = async (q: string) => {
    if (!storedPaper) {
      setError("PDF를 먼저 다운로드해주세요");
      return;
    }

    setIsLoading(true);
    setError(null);
    setQuestion(q);

    try {
      // Extract text from PDF
      const extractResult = await extractText(storedPaper.file_path);

      // Analyze with question
      const analysisResult = await analyzePaper(extractResult.text, q);

      setAnswer(analysisResult.answer);
    } catch (err) {
      setError(err instanceof Error ? err.message : "분석 중 오류 발생");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 md:relative md:inset-auto flex flex-col bg-gray-900 border-l border-gray-700 md:border-l">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-700">
        <h2 className="text-lg font-semibold text-white truncate">분석</h2>
        <button
          onClick={onClose}
          className="md:hidden px-3 py-1 text-gray-400 hover:text-white"
        >
          ✕
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {/* Paper Title */}
        <div>
          <p className="text-xs text-gray-500 mb-1">선택된 논문</p>
          <p className="text-sm text-white font-medium line-clamp-2">
            {paper.title}
          </p>
        </div>

        {/* PDF Status */}
        {!canAnalyze && (
          <div className="p-3 bg-yellow-900 text-yellow-100 rounded text-sm">
            📄 PDF를 먼저 다운로드해주세요. 그러면 분석할 수 있습니다.
          </div>
        )}

        {/* Preset Buttons */}
        {canAnalyze && (
          <div>
            <p className="text-xs text-gray-500 mb-2">빠른 분석</p>
            <div className="grid grid-cols-1 gap-2">
              {PRESET_QUESTIONS.map((preset) => (
                <button
                  key={preset.label}
                  onClick={() => handleAnalyze(preset.question)}
                  disabled={isLoading}
                  className="px-3 py-2 text-sm bg-blue-900 text-blue-100 rounded hover:bg-blue-800 disabled:opacity-50 disabled:cursor-not-allowed text-left"
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Custom Question */}
        {canAnalyze && (
          <div>
            <label className="block text-xs text-gray-500 mb-2">
              직접 질문하기
            </label>
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="논문에 대한 질문을 입력하세요..."
              className="w-full h-20 p-2 border border-gray-700 rounded bg-gray-800 text-white text-sm placeholder-gray-500 focus:outline-none focus:border-blue-500"
            />
            <button
              onClick={() => handleAnalyze(question)}
              disabled={isLoading || !question.trim()}
              className="mt-2 w-full px-3 py-2 bg-purple-600 text-white rounded text-sm hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading ? "분석 중..." : "분석"}
            </button>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="p-3 bg-red-900 text-red-100 rounded text-sm">
            ❌ {error}
          </div>
        )}

        {/* Loading Skeleton */}
        {isLoading && (
          <div className="space-y-2">
            <div className="h-4 bg-gray-700 rounded animate-pulse"></div>
            <div className="h-4 bg-gray-700 rounded animate-pulse"></div>
            <div className="h-4 bg-gray-700 rounded w-3/4 animate-pulse"></div>
          </div>
        )}

        {/* Answer */}
        {answer && !isLoading && (
          <div className="space-y-2">
            <p className="text-xs text-gray-500">분석 결과</p>
            <div className="prose prose-invert max-w-none text-sm">
              <Markdown>{answer}</Markdown>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
