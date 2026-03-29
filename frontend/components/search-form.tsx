"use client";

import { useState } from "react";
import { SearchFilters } from "@/lib/types";

interface SearchFormProps {
  onSubmit: (query: string, filters: SearchFilters) => void;
  isLoading: boolean;
}

export function SearchForm({ onSubmit, isLoading }: SearchFormProps) {
  const [query, setQuery] = useState("");
  const [recentSearches, setRecentSearches] = useState<string[]>(() => {
    if (typeof window !== "undefined") {
      const stored = localStorage.getItem("recentSearches");
      return stored ? JSON.parse(stored) : [];
    }
    return [];
  });

  const [limit, setLimit] = useState<5 | 10 | 20>(10);
  const [yearFrom, setYearFrom] = useState<number | undefined>();
  const [yearTo, setYearTo] = useState<number | undefined>();
  const [sources, setSources] = useState<Set<string>>(
    new Set(["arxiv", "crossref", "semantic_scholar"])
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (!query.trim()) return;

    // Add to recent searches
    const updated = [
      query,
      ...recentSearches.filter((s) => s !== query),
    ].slice(0, 5);
    setRecentSearches(updated);
    localStorage.setItem("recentSearches", JSON.stringify(updated));

    onSubmit(query, {
      limit,
      year_from: yearFrom,
      year_to: yearTo,
      sources: Array.from(sources) as any[],
    });
  };

  const handleSourceToggle = (source: string) => {
    const updated = new Set(sources);
    if (updated.has(source)) {
      updated.delete(source);
    } else {
      updated.add(source);
    }
    setSources(updated);
  };

  const handleRecentSearch = (search: string) => {
    setQuery(search);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {/* Query Input */}
      <div>
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="예: deep learning medical imaging"
          className="w-full h-24 p-3 border border-gray-700 rounded-lg bg-gray-900 text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
        />
      </div>

      {/* Filters */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {/* Limit */}
        <div>
          <label className="block text-sm text-gray-400 mb-2">검색 개수</label>
          <div className="flex gap-2">
            {([5, 10, 20] as const).map((n) => (
              <button
                key={n}
                type="button"
                onClick={() => setLimit(n)}
                className={`px-3 py-1 rounded text-sm ${
                  limit === n
                    ? "bg-blue-600 text-white"
                    : "bg-gray-800 text-gray-300 hover:bg-gray-700"
                }`}
              >
                {n}
              </button>
            ))}
          </div>
        </div>

        {/* Year From */}
        <div>
          <label className="block text-sm text-gray-400 mb-2">시작 연도</label>
          <input
            type="number"
            value={yearFrom ?? ""}
            onChange={(e) => setYearFrom(e.target.value ? parseInt(e.target.value) : undefined)}
            placeholder="2020"
            className="w-full px-3 py-1 border border-gray-700 rounded bg-gray-900 text-white placeholder-gray-500 text-sm focus:outline-none focus:border-blue-500"
          />
        </div>

        {/* Year To */}
        <div>
          <label className="block text-sm text-gray-400 mb-2">종료 연도</label>
          <input
            type="number"
            value={yearTo ?? ""}
            onChange={(e) => setYearTo(e.target.value ? parseInt(e.target.value) : undefined)}
            placeholder="2026"
            className="w-full px-3 py-1 border border-gray-700 rounded bg-gray-900 text-white placeholder-gray-500 text-sm focus:outline-none focus:border-blue-500"
          />
        </div>
      </div>

      {/* Sources */}
      <div>
        <label className="block text-sm text-gray-400 mb-2">출처</label>
        <div className="flex gap-3">
          {[
            { id: "arxiv", label: "arXiv" },
            { id: "crossref", label: "Crossref" },
            { id: "semantic_scholar", label: "Semantic Scholar" },
          ].map((source) => (
            <label key={source.id} className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={sources.has(source.id)}
                onChange={() => handleSourceToggle(source.id)}
                className="w-4 h-4"
              />
              <span className="text-sm text-gray-300">{source.label}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Submit Button */}
      <button
        type="submit"
        disabled={isLoading || !query.trim()}
        className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {isLoading ? "검색 중..." : "검색"}
      </button>

      {/* Recent Searches */}
      {recentSearches.length > 0 && (
        <div>
          <p className="text-xs text-gray-500 mb-2">최근 검색</p>
          <div className="flex flex-wrap gap-2">
            {recentSearches.map((search) => (
              <button
                key={search}
                type="button"
                onClick={() => handleRecentSearch(search)}
                className="px-3 py-1 bg-gray-800 text-gray-300 text-sm rounded hover:bg-gray-700"
              >
                {search}
              </button>
            ))}
          </div>
        </div>
      )}
    </form>
  );
}
