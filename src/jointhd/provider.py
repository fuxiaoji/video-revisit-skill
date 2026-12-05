"""OpenAI-compatible visual requests and an exact-request receipt cache."""
import base64
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import sqlite3
import time
from urllib.parse import urlsplit

import httpx


PROVIDERS = {
    'glm': ('https://open.bigmodel.cn/api/paas/v4', 'max_tokens'),
    'minimax': ('https://api.minimaxi.com/v1', 'max_completion_tokens'),
    'deepseek': ('https://api.deepseek.com', 'max_tokens'),
    'openai-compatible': ('', 'max_tokens'),
}


def make_prompt(pack):
    if 'prompt' in pack:
        return pack['prompt']
    sections = ['Use only supported observations. Give a concise answer and cite observed time ranges. '
                'State missing evidence when necessary. Reply in the language of the question.',pack['text']]
    if pack['context']:
        sections.append('Conversation context\n'+pack['context'])
    sections.append('User task\n'+pack['question'])
    return '\n\n'.join(x for x in sections if x)


def receipt_cost(usage):
    keys = ('JOINTHD_INPUT_PER_MILLION','JOINTHD_OUTPUT_PER_MILLION')
    if not usage or not all(k in os.environ for k in keys):
        return None
    price_input, price_output = [float(os.environ[k]) for k in keys]
    details = usage.get('prompt_tokens_details') or {}
    hits = usage.get('prompt_cache_hit_tokens',details.get('cached_tokens',0)) or 0
    hit_rate = float(os.environ.get('JOINTHD_CACHED_INPUT_PER_MILLION',price_input))
    prompt, completion = usage.get('prompt_tokens'), usage.get('completion_tokens')
    if prompt is None or completion is None:
        return None
    hits = min(prompt,hits)
    return {'amount':((prompt-hits)*price_input+hits*hit_rate+completion*price_output)/1e6,
            'currency':os.environ.get('JOINTHD_CURRENCY','CNY'),'basis':'configured rate and provider receipt'}


def answer(pack, cache, max_tokens=400, *, model=None, authorize=None):
    provider = os.environ.get('JOINTHD_PROVIDER','openai-compatible')
    if provider not in PROVIDERS:
        raise ValueError('Use glm, minimax, deepseek or openai-compatible for JOINTHD_PROVIDER')
    default_url, default_limit = PROVIDERS[provider]
    url = os.environ.get('JOINTHD_API_BASE',default_url).rstrip('/')
    model = model or os.environ.get('JOINTHD_MODEL')
    token = os.environ.get('JOINTHD_API_KEY')
    if not all((url,model,token)):
        raise ValueError('Set JOINTHD_API_BASE, JOINTHD_MODEL and JOINTHD_API_KEY to use --answer')
    endpoint = url if url.endswith('/chat/completions') else url+'/chat/completions'
    if provider=='glm':
        standard = urlsplit(endpoint)
        if (standard.scheme!='https' or standard.hostname!='open.bigmodel.cn'
                or standard.port not in (None,443) or standard.path!='/api/paas/v4/chat/completions'):
            raise ValueError('The glm profile uses the BigModel standard inference endpoint')
    content = [{'type':'text','text':make_prompt(pack)}]
    research_deepseek = pack['profile']=='research-repro' and model in ('deepseek-flash','deepseek-v4-flash')
    detail = os.environ.get('JOINTHD_IMAGE_DETAIL') or ('original' if research_deepseek else None)
    for image in pack['images']:
        image_type = mimetypes.guess_type(image)[0] or 'image/jpeg'
        item = {'url':f'data:{image_type};base64,'+base64.b64encode(Path(image).read_bytes()).decode()}
        if detail:
            item['detail'] = detail
        content.append({'type':'image_url','image_url':item})
    limit_field = os.environ.get('JOINTHD_MAX_TOKENS_FIELD',default_limit)
    if limit_field not in ('max_tokens','max_completion_tokens'):
        raise ValueError('Use max_tokens or max_completion_tokens for JOINTHD_MAX_TOKENS_FIELD')
    payload = {'model':model,'messages':[{'role':'user','content':content}],limit_field:max_tokens}
    if os.environ.get('JOINTHD_THINKING_DISABLED')=='1':
        payload['thinking'] = {'type':'disabled'}
    if provider=='glm':
        payload.update(do_sample=False,thinking={'type':'enabled'},reasoning_effort='low')
    if provider=='minimax':
        payload.update(temperature=0,thinking={'type':'disabled'})
    if research_deepseek:
        payload['response_format']={'type':'json_object'}
        payload['temperature']=0
        payload['thinking']={'type':'disabled'}
    key = hashlib.sha256(json.dumps([endpoint,payload],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    cache.mkdir(parents=True,exist_ok=True)
    pending = {'status':'unconfirmed','model':model,'usage':None,'cost':None,'receipt_key':key}
    if provider=='glm':
        # Keep the semantic cache key stable across existing caches, while making new wire calls traceable.
        payload['request_id'] = f'jointhd-{key[:48]}'
        pending['request_id'] = payload['request_id']
    with sqlite3.connect(cache/'answers.sqlite3',timeout=90) as db:
        db.execute('CREATE TABLE IF NOT EXISTS receipts (key TEXT PRIMARY KEY, body TEXT NOT NULL)')
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT body FROM receipts WHERE key=?',(key,)).fetchone()
        if row:
            result = json.loads(row[0])
            return {**result,'cache_hit':True,'api_calls':0,'incremental_cost':0}
        if authorize is not None and not authorize(key):
            return {**pending,'status':'budget_deferred','api_calls':0,'incremental_cost':0}
        # A committed claim prevents a retry after a crash or ambiguous response.
        db.execute('INSERT INTO receipts VALUES (?,?)',(key,json.dumps(pending)))
    started = time.perf_counter()
    try:
        with httpx.Client(timeout=85) as client:
            response = client.post(endpoint,headers={'Authorization':'Bearer '+token},json=payload)
        if not response.is_success:
            try:
                code = response.json().get('error', {}).get('code')
            except (ValueError, AttributeError):
                code = None
            result = {**pending,'status':f'http_{response.status_code}','provider_code':code}
        else:
            reply = response.json()
            message = reply['choices'][0]['message']
            result = {'status':'ok','model':reply.get('model',model),'provider_id':reply.get('id'),
                      'answer':message.get('content'),'usage':reply.get('usage'),'profile':provider,
                      'finish_reason':reply['choices'][0].get('finish_reason'),
                      'cost':receipt_cost(reply.get('usage'))}
    except (httpx.ConnectError,httpx.ConnectTimeout,httpx.PoolTimeout) as error:
        # HTTPX reports these before writing the HTTP request body.
        result = {**pending,'status':'not_sent','transport_error':type(error).__name__}
    except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError) as error:
        result = {**pending,'transport_error':type(error).__name__}
    result.update(receipt_key=key,api_seconds=time.perf_counter()-started)
    if 'request_id' in pending:
        result['request_id'] = pending['request_id']
    with sqlite3.connect(cache/'answers.sqlite3',timeout=90) as db:
        if result['status']=='not_sent' or result['status'].startswith('http_4'):
            db.execute('DELETE FROM receipts WHERE key=?',(key,))
        else:
            db.execute('UPDATE receipts SET body=? WHERE key=?',(json.dumps(result,ensure_ascii=False),key))
    return {**result,'cache_hit':False,'api_calls':1,
            'incremental_cost':result['cost']['amount'] if result['cost'] is not None else None}
