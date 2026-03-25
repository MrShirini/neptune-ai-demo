import asyncio
import json

from ffmpeg.asyncio import FFmpeg


async def get_file_duration(file_path, max_retries=3):
    for _ in range(max_retries):
        try:
            process = await asyncio.create_subprocess_exec(
                'ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', file_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                raise Exception(f"ffprobe error: {stderr.decode()}")

            probe = json.loads(stdout.decode())
            duration = float(probe['format']['duration'])
            duration = round(duration)
            if duration is not None:
                return duration
        except Exception as e:
            print(f"An error occurred: {e}")
            # Optionally, wait before retrying
            await asyncio.sleep(1)

    return None


async def ffmpeg_convert(input, final_audio):
    ffmpeg = (
        FFmpeg()
        .input(input)
        .output(final_audio, af="atempo=0.9")
    )
    await ffmpeg.execute()
