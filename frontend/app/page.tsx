"use client";

import { useState, useEffect } from "react";
import { Paper, StoredPaper, SearchFilters } from "@/lib/types";
import { searchPapers, fetchPdf, listStoredPapers } from "@/lib/mcp-client";
import { SearchForm } from "@/components/search-form";
import { PaperCard } from "@/components/paper-card";
import { AnalysisPanel } from "@/components/analysis-panel";
import { StoredPapersList } from "@/components/stored-papers-list";

export default function Home() {
  const [view, setView] = useState<"search" | "stored">("search");
  const [searchResults, setSearchResults] = useState<Paper[]>([]);
  const [selectedPaper, setSelectedPaper] = useState<Paper | null>(null);
  const [storedPaperMap, setStoredPaperMap] = useState<Record<string, StoredPaper>>({});
  const [isSearching, setIsSearching] = useState(false);
  const [downloadingIds, setDownloadingIds] = useState<Set<string>>(new Set());
  const [error, setError] = useState<string | null>(null);

  // Load stored papers on mount
  useEffect(() => {
    loadStoredPapers();
  }, []);

  const loadStoredPapers = async () => {
    try {
      const papers = await listStoredPapers();
      const map: Record<string, StoredPaper> = {};
      papers.forEach((p) => {
        if (p.paper_id) {
          map[p.paper_id] = p;
        }
      });
      setStoredPaperMap(map);
    } catch (err) {
      console.error("Failed to load stored papers:", err);
    }
  };

  const handleSearch = async (query: string, filters: SearchFilters) => {
    setIsSearching(true);
    setError(null);
    setSelectedPaper(null);

    try {
      const result = await searchPapers(query, filters);
      setSearchResults(result.papers);
    } catch (err) {
      setError(err instanceof Error ? err.message : "검색 실패");
      setSearchResults([]);
    } finally {
      setIsSearching(false);
    }
  };

  const handleFetchPdf = async (paper: Paper) => {
    setDownloadingIds((prev) => new Set(prev).add(paper.id));
    setError(null);

    try {
      const result = await fetchPdf(paper.id, paper.doi, paper.pdf_url);

      if (result.success && result.filename && result.file_path) {
        const stored: StoredPaper = {
          id: paper.id,
          paper_id: paper.id,
          filename: result.filename,
          file_path: result.file_path,
          size: result.size || 0,
          saved_at: new Date().toISOString(),
        };
        setStoredPaperMap((prev) => ({ ...prev, [paper.id]: stored }));
      } else {
        setError(result.reason || "PDF를 다운로드할 수 없습니다");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "다운로드 실패");
    } finally {
      setDownloadingIds((prev) => {
        const next = new Set(prev);
        next.delete(paper.id);
        return next;
      });
    }
  };

  const handleSelectForAnalysis = (paper: StoredPaper) => {
    // Find the original paper info, or create a minimal one
    const originalPaper = searchResults.find(
      (p) => p.id === paper.paper_id
    ) || {
      id: paper.paper_id || paper.filename,
      title: paper.filename,
      authors: [],
      source: "local",
      abstract: undefined,
    } as Paper;

    setSelectedPaper(originalPaper);
    setView("search");
  };

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      {/* Header */}
      <header className="border-b border-gray-800 sticky top-0 z-50 bg-gray-900/95">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between">
          <h1 className="text-xl font-bold">📚 논문 검색기</h1>
          <div className="flex gap-4">
            <button
              onClick={() => setView("search")}
              className={`px-4 py-2 rounded ${
                view === "search"
                  ? "bg-blue-600 text-white"
                  : "text-gray-400 hover:text-white"
              }`}
            >
              검색
            </button>
            <button
              onClick={() => setView("stored")}
              className={`px-4 py-2 rounded ${
                view === "stored"
                  ? "bg-blue-600 text-white"
                  : "text-gray-400 hover:text-white"
              }`}
            >
              저장된 논문 ({Object.keys(storedPaperMap).length})
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 py-6">
        {error && (
          <div className="mb-4 p-4 bg-red-900 text-red-100 rounded">
            <p>❌ {error}</p>
          </div>
        )}

        {view === "search" ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left: Search & Results */}
            <div className="lg:col-span-2 space-y-6">
              <SearchForm onSubmit={handleSearch} isLoading={isSearching} />

              {/* Results */}
              {searchResults.length > 0 && (
                <div>
                  <p className="text-sm text-gray-400 mb-4">
                    {searchResults.length}개의 논문을 찾았습니다
                  </p>
                  <div className="space-y-3">
                    {searchResults.map((paper) => (
                      <PaperCard
                        key={paper.id}
                        paper={paper}
                        isDownloading={downloadingIds.has(paper.id)}
                        isDownloaded={!!storedPaperMap[paper.id]}
                        onViewDetails={setSelectedPaper}
                        onFetchPdf={handleFetchPdf}
                        onAnalyze={setSelectedPaper}
                      />
                    ))}
                  </div>
                </div>
              )}

              {!isSearching && searchResults.length === 0 && (
                <div className="text-center py-12">
                  <p className="text-gray-500">검색 결과가 없습니다</p>
                </div>
              )}
            </div>

            {/* Right: Analysis Panel */}
            <div className="lg:col-span-1">
              <AnalysisPanel
                paper={selectedPaper}
                storedPaper={selectedPaper ? storedPaperMap[selectedPaper.id] : undefined}
                onClose={() => setSelectedPaper(null)}
              />
            </div>
          </div>
        ) : (
          <StoredPapersList onSelectForAnalysis={handleSelectForAnalysis} />
        )}
      </div>
    </div>
  );
}
