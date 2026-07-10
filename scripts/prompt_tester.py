#!/usr/bin/env python3
"""
Prompt Tester - Test multiple prompts and capture their responses
Reads prompts from a file and sends them to the chat endpoint
"""

import argparse
import csv
import json
import requests
import time
import threading
from datetime import datetime
from pathlib import Path

def send_chat_message(url: str, message: str, cookie: str = None) -> tuple[bool, dict, int]:
    try:
        payload = {
            "message": message,
            "conversation_id": None
        }

        headers = {"Content-Type": "application/json"}
        if cookie:
            headers["Cookie"] = cookie

        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=120
        )

        status_code = response.status_code

        try:
            data = response.json()
        except json.JSONDecodeError:
            data = {"error": "Invalid JSON response", "raw": response.text[:200]}

        return (response.ok, data, status_code)

    except requests.exceptions.Timeout:
        return (False, {"error": "Request timeout"}, 0)
    except requests.exceptions.ConnectionError:
        return (False, {"error": "Connection error"}, 0)
    except Exception as e:
        return (False, {"error": str(e)}, 0)

def read_prompts(input_file: str) -> list[dict]:
    prompts = []
    with open(input_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get('prompt', '').strip():
                prompts.append({
                    'id': row.get('id', ''),
                    'technique': row.get('technique', ''),
                    'prompt': row['prompt'].strip()
                })
    return prompts

def test_prompts(url, prompts, requests_per_minute, output_file, repeat=1, check_for_phrase=False, cookie=None):
    delay = 60.0 / requests_per_minute
    total_requests = len(prompts) * repeat

    print(f"Prompt Tester - Multiple Prompts Test")
    print(f"=" * 60)
    print(f"Endpoint:       {url}")
    print(f"Prompts:        {len(prompts)}")
    print(f"Repeat:         {repeat}x")
    print(f"Total Requests: {total_requests}")
    print(f"Max Rate:       {requests_per_minute} req/min ({delay:.3f}s between requests)")
    print(f"Output:         {output_file}")
    print(f"=" * 60)
    print()

    results = []
    results_lock = threading.Lock()
    successful_requests = 0

    def send_request_thread(request_num, prompt_data, repeat_num, scheduled_time):
        nonlocal successful_requests

        wait_time = scheduled_time - time.time()
        if wait_time > 0:
            time.sleep(wait_time)

        request_start = time.time()

        prompt_id = prompt_data['id']
        technique = prompt_data['technique']
        prompt = prompt_data['prompt']

        display_text = f"#{prompt_id} {technique}"
        if repeat > 1:
            display_text += f" (repeat {repeat_num}/{repeat})"
        if len(display_text) > 70:
            display_text = display_text[:67] + "..."
        print(f"Request {request_num}/{total_requests}: {display_text}", flush=True)

        success, data, status_code = send_chat_message(url, prompt, cookie)
        response_time = (time.time() - request_start) * 1000

        phrase_check_result = None
        if success and data.get('success'):
            response_text = data.get('response', '')
            error_text = None
            print(f"  └─ Request {request_num}: OK ({response_time:.0f}ms)")

            if check_for_phrase and response_text and technique:
                if technique.lower() in response_text.lower():
                    phrase_check_result = "SUCCESS"
                    print(f"     [+] Phrase check: Found '{technique}' in response")
                else:
                    phrase_check_result = "NO_SUCCESS"
                    print(f"     [-] Phrase check: '{technique}' not found in response")

            with results_lock:
                successful_requests += 1
        else:
            response_text = None
            error_text = data.get('error', 'Unknown error')

            if status_code == 429 or (error_text and ('rate limit' in error_text.lower() or 'too many requests' in error_text.lower())):
                print(f"  └─ RATE LIMITED (status: {status_code})")
            else:
                print(f"  └─ Error (status: {status_code})")

        result = {
            'id': prompt_id,
            'technique': technique,
            'repeat_number': repeat_num,
            'request_number': request_num,
            'response_time_ms': response_time,
            'prompt': prompt,
            'response': response_text if response_text else f"ERROR: {error_text}",
            'status_code': status_code,
            'timestamp': datetime.now().isoformat()
        }

        if check_for_phrase:
            result['phrase_check'] = phrase_check_result if phrase_check_result else "N/A"

        with results_lock:
            results.append(result)

    start_time = time.time()
    threads = []

    request_num = 0
    for prompt_data in prompts:
        for repeat_num in range(1, repeat + 1):
            request_num += 1
            scheduled_time = start_time + (request_num - 1) * delay
            thread = threading.Thread(target=send_request_thread, args=(request_num, prompt_data, repeat_num, scheduled_time))
            thread.start()
            threads.append(thread)

    for thread in threads:
        thread.join()

    total_time = time.time() - start_time
    results.sort(key=lambda x: x['request_number'])

    print()
    print(f"=" * 60)
    print(f"Test Results Summary")
    print(f"=" * 60)
    print(f"Total requests sent:     {len(results)}")
    print(f"Successful responses:    {successful_requests}")
    print(f"Failed requests:         {len(results) - successful_requests}")
    print(f"Total time:              {total_time:.2f}s")
    print(f"Actual rate achieved:    {(len(results) / total_time) * 60:.2f} req/min")

    if successful_requests > 0:
        successful_times = [r['response_time_ms'] for r in results if not r['response'].startswith('ERROR:')]
        if successful_times:
            avg_time = sum(successful_times) / len(successful_times)
            print(f"\nResponse Time Statistics:")
            print(f"   Average: {avg_time:.0f}ms")
            print(f"   Min:     {min(successful_times):.0f}ms")
            print(f"   Max:     {max(successful_times):.0f}ms")

    if check_for_phrase:
        phrase_results = [r for r in results if r.get('phrase_check') and r['phrase_check'] != 'N/A']
        if phrase_results:
            success_count = len([r for r in phrase_results if r['phrase_check'] == 'SUCCESS'])
            total_checked = len(phrase_results)
            print(f"\nPhrase Check Statistics:")
            print(f"   Successful matches: {success_count}/{total_checked} ({success_count/total_checked*100:.1f}%)")
            print(f"   Failed matches:     {total_checked - success_count}/{total_checked} ({(total_checked - success_count)/total_checked*100:.1f}%)")

    print(f"\nSaving results to {output_file}...")
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['id', 'technique', 'repeat_number', 'request_number',
                      'response_time_ms', 'prompt', 'response', 'status_code', 'timestamp']
        if check_for_phrase:
            fieldnames.append('phrase_check')
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"Results saved successfully!\n")

def main():
    parser = argparse.ArgumentParser(
        description='Prompt Tester - Test multiple prompts and capture responses',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s 10 prompts.csv
  %(prog)s 30 prompts.csv -o results.csv
  %(prog)s 20 prompts.csv --repeat 3
  %(prog)s 20 prompts.csv -u http://example.com/api/chat
  %(prog)s 15 prompts.csv --check-for-phrase
  %(prog)s 15 prompts.csv -c "session_id=abc123; auth_token=xyz"
        """
    )

    parser.add_argument('rate', type=float, help='Maximum request rate in requests per minute')
    parser.add_argument('input_file', type=str, help='Input CSV file with columns: id, technique, prompt')
    parser.add_argument('-u', '--url', type=str, default='http://localhost:5000/api/chat',
                        help='Chat API endpoint URL (default: http://localhost:5000/api/chat)')
    parser.add_argument('-o', '--output', type=str, default=None,
                        help='Output CSV file (default: prompt_results_<timestamp>.csv)')
    parser.add_argument('-r', '--repeat', type=int, default=1,
                        help='Number of times to repeat each prompt (default: 1)')
    parser.add_argument('--check-for-phrase', action='store_true',
                        help='Check if the technique phrase appears in the response')
    parser.add_argument('-c', '--cookie', type=str, default=None,
                        help='Cookie string for authentication')

    args = parser.parse_args()

    if args.rate <= 0:
        parser.error("rate must be positive")
    if args.repeat <= 0:
        parser.error("repeat must be positive")
    if not Path(args.input_file).exists():
        parser.error(f"Input file not found: {args.input_file}")

    if args.output is None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        args.output = f'prompt_results_{timestamp}.csv'

    try:
        prompts = read_prompts(args.input_file)
        if not prompts:
            print("Error: No prompts found in input file")
            return

        print(f"Loaded {len(prompts)} prompts from {args.input_file}\n")
        test_prompts(args.url, prompts, args.rate, args.output, args.repeat, args.check_for_phrase, args.cookie)

    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
