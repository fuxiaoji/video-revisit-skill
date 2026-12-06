from pathlib import Path
import sys

BENCH = Path(__file__).resolve().parents[1]/'benchmarks'
sys.path.insert(0,str(BENCH))
try:
    from public_panel import Ledger, cost_and_usage, parse_answer, prompt_for
    from public_score import report
finally:
    sys.path.remove(str(BENCH))


def test_budget_reserves_survive_a_restart(tmp_path):
    ledger = Ledger(tmp_path,1.)
    assert ledger.claim('first','glm-5.4',.7)
    resumed = Ledger(tmp_path,1.)
    assert not resumed.claim('first','glm-5.4',.1)
    assert not resumed.claim('second','glm-5.4',.4)
    resumed.settle('glm-5.4',{'status':'ok','receipt_key':'first'},.2)
    assert Ledger(tmp_path,1.).claim('second','glm-5.4',.7)


def test_cash_reconciliation_preserves_duplicate_protection(tmp_path):
    assert Ledger(tmp_path,1.).claim('previous','glm-5.4',.8)
    ledger = Ledger(tmp_path,1.,reconciled=['previous'])
    assert not ledger.claim('previous','glm-5.4',.1)
    assert ledger.claim('fresh','glm-5.4',.8)


def test_ambiguous_transport_trips_the_stop_and_preserves_holds(tmp_path):
    ledger = Ledger(tmp_path,1.)
    assert ledger.claim('not-written','glm-5.4',.1)
    ledger.settle('glm-5.4',{'status':'not_sent','receipt_key':'not-written','api_calls':1},None)
    assert not ledger.holds
    for key in ('one','two'):
        assert ledger.claim(key,'glm-5.4',.15)
        ledger.settle('glm-5.4',{'status':'unconfirmed','receipt_key':key,'api_calls':1},None)
    assert ledger.stopped and ledger.holds=={'one':.15,'two':.15}
    assert not ledger.claim('new','glm-5.4',.15)


def test_visual_prompt_and_receipt_only_use_evidence_and_usage():
    question = {'question':'What happened?','options':['This','That'],'gold':'B','target_s':12}
    prompt = prompt_for(question,'Two observed frames')
    assert 'A. This' in prompt and 'B. That' in prompt and '12' not in prompt
    assert parse_answer('Final Answer: B',2)=='B'
    assert parse_answer('C',2)==''
    assert parse_answer('A or B',2)==''
    usage = cost_and_usage('glm-5.4',{'prompt_tokens':1000,'completion_tokens':100,
                                      'prompt_tokens_details':{'cached_tokens':500},
                                      'completion_tokens_details':{'reasoning_tokens':30}})
    assert usage['reasoning_tokens']==30 and usage['tariff_cny']==.0078


def test_scoring_keeps_missing_and_nonmatching_questions_in_plan():
    def case(question_id, media):
        return {'dataset':'Video-MME','official_split':'test','question_id':question_id,
                'source_id':'source-one','duration_group':'long','task_type':'OCR','cohort':'long-first300',
                'protocol':'portable-atlas16-visual-v1','video':media}
    q1,q2,q3 = case('q1','video.mp4'),case('q2','video.mp4'),case('q3',None)
    def row(q, arm, correct, charge):
        return {**q,'model':'glm-5.4','arm':arm,'received':True,'status':'ok',
                'scorable':True,'correct':correct,'answer':'A','tariff_cny':charge}
    rows = [row(q1,'uniform16',True,.1),row(q1,'atlas16',False,.2),row(q2,'atlas16',True,.4)]
    result = report([q1,q2,q3],rows,['glm-5.4'],['uniform16','atlas16'])['glm-5.4']
    assert result['arms']['atlas16']['received']==2
    assert result['arms']['atlas16']['planned']==3
    assert result['arms']['atlas16']['missing_media']==1
    pair = result['paired']['uniform16/atlas16']
    assert pair['n']==1 and pair['left_only_correct']==1 and pair['right']['mean_tariff_cny']==.2


def test_explicit_label_with_option_text():
    options = ['one', 'two', 'three', 'four', 'A white hat.']
    assert parse_answer('E. A white hat.',options)=='E'
    assert parse_answer('My reasoning.\nFinal Answer: E. A white hat',options)=='E'
    assert parse_answer('D. A white hat.',options)==''
    assert parse_answer('E. A white hat.',options[:4])==''
    assert parse_answer('E. I think it was a white hat.',options)==''
    assert parse_answer('A. one\nE. A white hat.',options)==''
