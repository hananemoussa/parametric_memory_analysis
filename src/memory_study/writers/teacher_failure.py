"""Local orchestration: retain exhausted native teacher failures without extra retries."""
import json
import os
import threading
import time
import traceback
from pathlib import Path
from memory_study.core import write_json


def failure_for(root, source_id, source_hash):
    path = Path(root) / 'artifacts/lift_failures' / (source_id + '.json')
    if not path.exists():
        return None
    record = json.loads(path.read_text())
    assert record['source_id'] == source_id and record['source_hash'] == source_hash
    assert record['status'] == 'writer_error'
    return record


def sample_source(server, messages, structure, source, root):
    """Native retry budget is untouched; drain native worker before moving on."""
    from lift.synqa.synqa_server import ServerError
    if failure_for(root, source['source_id'], source['source_hash']):
        return None
    before = set(threading.enumerate())
    try:
        return [response.model_dump_json() for response in server.batch_sampling(messages, structure=structure)]
    except ServerError as error:
        record = {k: source[k] for k in ('source_id', 'source_hash', 'cache_key')}
        record.update(status='writer_error', stage='native_teacher', exception=str(error),
                      traceback=traceback.format_exc(), slurm_job_id=os.environ.get('SLURM_JOB_ID'),
                      retry_policy='Native max_retries=4 exhausted; no additional source retry')
        write_json(Path(root)/'artifacts/lift_failures'/(source['source_id']+'.json'), record, immutable=True)
        write_json(Path(source['directory'])/'failed.json', record, immutable=True)
        return None
    finally:
        deadline = time.monotonic() + 600
        for worker in set(threading.enumerate()) - before:
            if '_worker_thread_main' in worker.name:
                worker.join(max(0, deadline - time.monotonic()))
                if worker.is_alive():
                    raise RuntimeError('Native teacher worker has not drained; stop shard to preserve concurrency bound')
