# This is the fixed section for run_analysis function
# Lines 140-179 replacement

        # Create job-specific output directory
        job_output_dir = OUTPUT_DIR / job_id
        job_output_dir.mkdir(parents=True, exist_ok=True)

        # Build command with job-specific output directory
        cmd = [str(ANALYZER_SCRIPT), file_path, "--provider", provider, "--output", str(job_output_dir)]
        if model:
            cmd.extend(["--model", model])

        # Update progress
        analysis_jobs[job_id]["progress"] = 40
        analysis_jobs[job_id]["message"] = f"Analyzing with {provider.upper()}..."

        # Run analysis using subprocess
        result_proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=str(ROOT_DIR)
        )

        # Parse the JSON output from job-specific directory
        await asyncio.sleep(1)
        output_files = sorted(job_output_dir.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)

        if not output_files:
            error_msg = result_proc.stderr if result_proc.stderr else result_proc.stdout
            raise Exception(f"No output files generated. Error: {error_msg}")

        json_path = output_files[0]
        with open(json_path, 'r') as f:
            result = json.load(f)

        # Update progress
        analysis_jobs[job_id]["progress"] = 80
        analysis_jobs[job_id]["message"] = "Reports generated!"

        # Find the corresponding HTML and markdown files
        base_name = json_path.stem
        html_path = job_output_dir / f"{base_name}.html"
        md_path = job_output_dir / f"{base_name}.md"
