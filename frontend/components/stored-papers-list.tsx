"use client";

import { useEffect, useState } from "react";
import { StoredPaper } from "@/lib/types";
import { listStoredPapers, deleteStoredPaper } from "@/lib/mcp-client";

interface StoredPapersListProps {
  onSelectForAnalysis: (paper: StoredPaper) => void;
}

export function StoredPapersList({ onSelectForAnalysis }: StoredPapersListProps) {
  const [papers, setPapers] = useState<StoredPaper[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  const loadPapers = async () => {
    setLoading(true);
    setError(null);

    try {
      const result = await listStoredPapers();
      setPapers(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "논문 목록을 불러올 수 없습니다");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPapers();
  }, []);

  const handleDelete = async (filename: string) => {
    try {
      await deleteStoredPaper(filename);
      setPapers(papers.filter((p) => p.filename !== filename));
      setDeleteConfirm(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "삭제 중 오류 발생");
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes}B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)}KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)}MB`;
  };

  const formatDate = (isoString: string) => {
    try {
      return new Date(isoString).toLocaleDateString("ko-KR");
    } catch {
      return isoString;
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <p className="text-gray-400">논문 목록을 불러오는 중...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-red-900 text-red-100 rounded">
        <p>❌ {error}</p>
        <button
          onClick={loadPapers}
          className="mt-2 px-3 py-1 bg-red-800 rounded text-sm hover:bg-red-700"
        >
          다시 시도
        </button>
      </div>
    );
  }

  if (papers.length === 0) {
    return (
      <div className="flex items-center justify-center py-8">
        <p className="text-gray-400">저장된 논문이 없습니다</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {papers.map((paper) => (
        <div
          key={paper.filename}
          className="flex items-center justify-between p-3 border border-gray-700 rounded bg-gray-900 hover:border-gray-600"
        >
          <div className="flex-1 min-w-0">
            <p className="text-sm text-white truncate">{paper.filename}</p>
            <p className="text-xs text-gray-500">
              {formatFileSize(paper.size)} • {formatDate(paper.saved_at)}
            </p>
          </div>

          <div className="flex gap-2 flex-shrink-0">
            <button
              onClick={() => onSelectForAnalysis(paper)}
              className="px-3 py-1 text-xs bg-purple-900 text-purple-100 rounded hover:bg-purple-800"
            >
              분석
            </button>

            {deleteConfirm === paper.filename ? (
              <>
                <button
                  onClick={() => handleDelete(paper.filename)}
                  className="px-3 py-1 text-xs bg-red-700 text-white rounded hover:bg-red-600"
                >
                  확인
                </button>
                <button
                  onClick={() => setDeleteConfirm(null)}
                  className="px-3 py-1 text-xs bg-gray-700 text-gray-300 rounded hover:bg-gray-600"
                >
                  취소
                </button>
              </>
            ) : (
              <button
                onClick={() => setDeleteConfirm(paper.filename)}
                className="px-3 py-1 text-xs bg-gray-700 text-gray-300 rounded hover:bg-gray-600"
              >
                삭제
              </button>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
