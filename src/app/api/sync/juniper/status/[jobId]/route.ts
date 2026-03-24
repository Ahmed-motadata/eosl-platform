import { NextRequest, NextResponse } from 'next/server';
import fs from 'fs';
import { jobStore } from '../../route';

interface RouteParams {
    params: Promise<{ jobId: string }>;
}

/**
 * GET /api/sync/juniper/status/[jobId]
 * Returns a Server-Sent Events stream of log lines + job status.
 */
export async function GET(request: NextRequest, { params }: RouteParams) {
    const { jobId } = await params;
    const job = jobStore.get(jobId);

    if (!job) {
        return NextResponse.json({ error: 'Job not found.' }, { status: 404 });
    }

    const encoder = new TextEncoder();

    const stream = new ReadableStream({
        async start(controller) {
            let offset = 0;

            const sendLine = (line: string) => {
                controller.enqueue(encoder.encode(`data: ${JSON.stringify({ line })}\n\n`));
            };

            const sendStatus = (status: string) => {
                controller.enqueue(encoder.encode(`data: ${JSON.stringify({ status })}\n\n`));
            };

            // Poll the log file every 500ms, tail new bytes
            const poll = setInterval(() => {
                try {
                    const { logPath } = jobStore.get(jobId) ?? job;
                    const stat = fs.statSync(logPath);
                    if (stat.size > offset) {
                        const buf = Buffer.alloc(stat.size - offset);
                        const fd = fs.openSync(logPath, 'r');
                        fs.readSync(fd, buf, 0, buf.length, offset);
                        fs.closeSync(fd);
                        offset = stat.size;

                        const newLines = buf.toString('utf-8').split('\n');
                        for (const line of newLines) {
                            if (line.trim()) sendLine(line);
                        }
                    }
                } catch {
                    // file may not exist yet
                }

                const currentJob = jobStore.get(jobId);
                if (currentJob && currentJob.status !== 'running') {
                    sendStatus(currentJob.status);
                    clearInterval(poll);
                    controller.close();
                }
            }, 500);

            // Close stream if client disconnects
            request.signal.addEventListener('abort', () => {
                clearInterval(poll);
                controller.close();
            });
        },
    });

    return new NextResponse(stream, {
        headers: {
            'Content-Type': 'text/event-stream',
            'Cache-Control': 'no-cache',
            Connection: 'keep-alive',
        },
    });
}

/**
 * DELETE /api/sync/juniper/status/[jobId]
 * Aborts a running sync by sending SIGTERM to the child process.
 */
export async function DELETE(_request: NextRequest, { params }: RouteParams) {
    const { jobId } = await params;
    const job = jobStore.get(jobId);

    if (!job) {
        return NextResponse.json({ error: 'Job not found.' }, { status: 404 });
    }

    if (job.status !== 'running') {
        return NextResponse.json({ error: `Job is not running (status: ${job.status}).` }, { status: 409 });
    }

    // Mark aborted immediately so the close handler skips the upsert phase
    jobStore.set(jobId, { ...job, status: 'aborted' });

    if (job.child) {
        try {
            job.child.kill('SIGTERM');
        } catch {
            // already dead — that's fine
        }
    }

    return NextResponse.json({ message: 'Abort signal sent.' });
}
