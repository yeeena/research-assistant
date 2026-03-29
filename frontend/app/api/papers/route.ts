import { NextRequest, NextResponse } from "next/server";

const MCP_SERVER_URL = process.env.MCP_SERVER_URL || "http://localhost:8000";

export async function GET(request: NextRequest) {
  try {
    const response = await fetch(`${MCP_SERVER_URL}/tools/list_papers`, {
      method: "GET",
    });

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(error, { status: response.status });
    }

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error("List papers API error:", error);
    return NextResponse.json(
      { error: "Failed to list papers" },
      { status: 503 }
    );
  }
}

export async function DELETE(request: NextRequest) {
  try {
    const filename = request.nextUrl.searchParams.get("filename");

    if (!filename) {
      return NextResponse.json(
        { error: "Missing filename parameter" },
        { status: 400 }
      );
    }

    const response = await fetch(
      `${MCP_SERVER_URL}/tools/delete_paper/${encodeURIComponent(filename)}`,
      {
        method: "DELETE",
      }
    );

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(error, { status: response.status });
    }

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error("Delete paper API error:", error);
    return NextResponse.json(
      { error: "Failed to delete paper" },
      { status: 503 }
    );
  }
}
