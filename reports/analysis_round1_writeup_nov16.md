# Parametric-memory analysis: first results write-up

Generated 2026-11-16T14:01:36.823719+00:00.

This report contains completed frozen test shards only. Development and technical-check results are excluded. Incomplete cells remain incomplete; partial results must not be interpreted as the full64-family experiment.

## Completion

| Scope | Method | Reported shards | States | Completed reads |
|---|---|---:|---|---:|
| primary | ga | 24 | {'ok': 24} | 31623 |
| primary | d2l | 24 | {'ok': 24} | 31623 |
| primary | lift | 24 | {'ok': 22, 'completed_with_failures': 2} | 31598 |
| variants | ga | 32 | {'ok': 32} | 114688 |
| variants | d2l | 32 | {'ok': 32} | 114688 |
| variants | lift | 32 | {'ok': 27, 'completed_with_failures': 5} | 114272 |
| benchmarks | ga | 36 | {'ok': 36} | 1536 |
| benchmarks | d2l | 36 | {'ok': 36} | 1536 |
| benchmarks | lift | 36 | {'ok': 33, 'completed_with_failures': 3} | 1530 |
| retrieval | ga | 24 | {'ok': 24} | 22968 |
| retrieval | d2l | 24 | {'ok': 24} | 22968 |
| retrieval | lift | 24 | {'ok': 22, 'completed_with_failures': 2} | 22923 |
| read_extensions | ga | 16 | {'ok': 16} | 5381 |
| read_extensions | d2l | 16 | {'ok': 16} | 5381 |
| read_extensions | lift | 16 | {'ok': 15, 'completed_with_failures': 1} | 5377 |
| preservation | ga | 32 | {'ok': 32} | 55680 |
| preservation | d2l | 32 | {'ok': 32} | 55680 |
| preservation | lift | 32 | {'ok': 32} | 55680 |
| partitions | ga | 32 | {'ok': 32} | 1024 |
| partitions | d2l | 32 | {'ok': 32} | 1024 |
| partitions | lift | 0 | {} | 0 |
| incremental | ga | 32 | {'ok': 32} | 7168 |
| incremental | d2l | 32 | {'ok': 32} | 7168 |
| incremental | lift | 32 | {'ok': 32} | 7168 |
| controlled_babilong | ga | 40 | {'ok': 40} | 4080 |
| controlled_babilong | d2l | 40 | {'ok': 40} | 4080 |
| controlled_babilong | lift | 40 | {'ok': 39, 'completed_with_failures': 1} | 4077 |
| seeds/seed43 | ga | 0 | {} | 0 |
| seeds/seed43 | d2l | 0 | {} | 0 |
| seeds/seed43 | lift | 32 | {'ok': 32} | 4096 |
| seeds/seed44 | ga | 0 | {} | 0 |
| seeds/seed44 | d2l | 0 | {} | 0 |
| seeds/seed44 | lift | 32 | {'ok': 32} | 4096 |

## Paired contrasts

| Scope | Method | Dataset / probe / source variant | Contrast | Families | Difference |95% interval|
|---|---|---|---|---:|---:|---|
|benchmarks|d2l|babilong/qa1 / natural / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|benchmarks|d2l|babilong/qa1 / natural / generation / original|P-W|64|0.0|[0.0, 0.0]|
|benchmarks|d2l|babilong/qa2 / natural / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|benchmarks|d2l|babilong/qa2 / natural / generation / original|P-W|64|0.0|[0.0, 0.0]|
|benchmarks|d2l|babilong/qa3 / natural / generation / original|P-M0|64|-0.046875|[-0.109375, 0.0]|
|benchmarks|d2l|babilong/qa3 / natural / generation / original|P-W|64|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/cpp / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/cpp / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/go / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/go / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/java / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/java / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/python / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/python / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/rust / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/rust / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/typescript / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|d2l|repoqa/typescript / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|ga|babilong/qa1 / natural / generation / original|P-M0|64|0.109375|[0.03125, 0.1875]|
|benchmarks|ga|babilong/qa1 / natural / generation / original|P-W|64|-0.046875|[-0.109375, 0.015625]|
|benchmarks|ga|babilong/qa2 / natural / generation / original|P-M0|64|0.03125|[0.0, 0.078125]|
|benchmarks|ga|babilong/qa2 / natural / generation / original|P-W|64|-0.015625|[-0.078125, 0.046875]|
|benchmarks|ga|babilong/qa3 / natural / generation / original|P-M0|64|0.1875|[0.078125, 0.296875]|
|benchmarks|ga|babilong/qa3 / natural / generation / original|P-W|64|0.015625|[-0.078125, 0.109375]|
|benchmarks|ga|repoqa/cpp / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|ga|repoqa/cpp / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|ga|repoqa/go / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|ga|repoqa/go / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|ga|repoqa/java / function / generation / original|P-M0|8|0.0625|[0.0, 0.1875]|
|benchmarks|ga|repoqa/java / function / generation / original|P-W|8|0.0625|[0.0, 0.1875]|
|benchmarks|ga|repoqa/python / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|ga|repoqa/python / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|ga|repoqa/rust / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|ga|repoqa/rust / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|ga|repoqa/typescript / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|ga|repoqa/typescript / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|lift|babilong/qa1 / natural / generation / original|P-M0|64|0.421875|[0.296875, 0.546875]|
|benchmarks|lift|babilong/qa1 / natural / generation / original|P-W|64|0.265625|[0.09375, 0.4375]|
|benchmarks|lift|babilong/qa2 / natural / generation / original|P-M0|64|0.03125|[0.0, 0.078125]|
|benchmarks|lift|babilong/qa2 / natural / generation / original|P-W|64|-0.078125|[-0.15625, -0.015625]|
|benchmarks|lift|babilong/qa3 / natural / generation / original|P-M0|64|0.125|[0.03125, 0.234375]|
|benchmarks|lift|babilong/qa3 / natural / generation / original|P-W|64|0.078125|[-0.03125, 0.1875]|
|benchmarks|lift|repoqa/cpp / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/cpp / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/go / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/go / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/java / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/java / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/python / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/python / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/rust / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/rust / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/typescript / function / generation / original|P-M0|8|0.0|[0.0, 0.0]|
|benchmarks|lift|repoqa/typescript / function / generation / original|P-W|8|0.0|[0.0, 0.0]|
|controlled_babilong|d2l|babilong/qa1 / atomic / generation / original|P-M0|31|0.0|[0.0, 0.0]|
|controlled_babilong|d2l|babilong/qa1 / joint / generation / original|P-M0|31|0.0|[0.0, 0.0]|
|controlled_babilong|d2l|babilong/qa2 / atomic / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|controlled_babilong|d2l|babilong/qa2 / joint / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|controlled_babilong|d2l|babilong/qa3 / atomic / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|controlled_babilong|d2l|babilong/qa3 / joint / generation / original|P-M0|64|-0.046875|[-0.109375, 0.0]|
|controlled_babilong|ga|babilong/qa1 / atomic / generation / original|P-M0|31|0.0967741935483871|[0.0, 0.22580645161290322]|
|controlled_babilong|ga|babilong/qa1 / joint / generation / original|P-M0|31|0.12903225806451613|[0.03225806451612903, 0.25806451612903225]|
|controlled_babilong|ga|babilong/qa2 / atomic / generation / original|P-M0|64|0.04296875|[0.01171875, 0.078125]|
|controlled_babilong|ga|babilong/qa2 / joint / generation / original|P-M0|64|0.0234375|[0.0, 0.0625]|
|controlled_babilong|ga|babilong/qa3 / atomic / generation / original|P-M0|64|0.10937499999999997|[0.07291666666666667, 0.14843749999999994]|
|controlled_babilong|ga|babilong/qa3 / joint / generation / original|P-M0|64|0.1875|[0.078125, 0.296875]|
|controlled_babilong|lift|babilong/qa1 / atomic / generation / original|P-M0|31|0.0|[0.0, 0.0]|
|controlled_babilong|lift|babilong/qa1 / joint / generation / original|P-M0|31|0.22580645161290322|[0.14516129032258066, 0.3064516129032258]|
|controlled_babilong|lift|babilong/qa2 / atomic / generation / original|P-M0|64|0.015625|[0.0, 0.03515625]|
|controlled_babilong|lift|babilong/qa2 / joint / generation / original|P-M0|64|0.1953125|[0.1328125, 0.265625]|
|controlled_babilong|lift|babilong/qa3 / atomic / generation / original|P-M0|64|0.0078125|[0.0, 0.018229166666666664]|
|controlled_babilong|lift|babilong/qa3 / joint / generation / original|P-M0|64|0.1796875|[0.09375, 0.265625]|
|incremental|d2l|synthetic / category / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|incremental|d2l|synthetic / value / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|incremental|ga|synthetic / category / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|incremental|ga|synthetic / value / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|incremental|lift|synthetic / category / generation / original|P-M0|64|0.010044642857142856|[0.0033482142857142855, 0.01897321428571428]|
|incremental|lift|synthetic / value / generation / original|P-M0|64|0.20758928571428564|[0.16741071428571438, 0.25]|
|preservation|d2l|gsm8k / number / generation / original|P-M0|64|-0.29150390625|[-0.38525390625, -0.19791666666666666]|
|preservation|d2l|ifeval / instruction / generation / original|P-M0|64|-0.4488932291666667|[-0.5607096354166666, -0.3343017578125001]|
|preservation|d2l|mmlu_pro / option / likelihood / original|P-M0|64|-0.21412627551020408|[-0.3102718431122449, -0.12197066326530612]|
|preservation|ga|gsm8k / number / generation / original|P-M0|64|-0.3009440104166667|[-0.39453125, -0.20784505208333334]|
|preservation|ga|ifeval / instruction / generation / original|P-M0|64|-0.25439453125|[-0.35546875, -0.1538045247395834]|
|preservation|ga|mmlu_pro / option / likelihood / original|P-M0|64|-0.08242984693877552|[-0.16087372448979592, -0.007170758928571486]|
|preservation|lift|gsm8k / number / generation / original|P-M0|64|-0.291015625|[-0.3846028645833333, -0.19791666666666666]|
|preservation|lift|ifeval / instruction / generation / original|P-M0|64|-0.3271484375|[-0.423828125, -0.23079020182291674]|
|preservation|lift|mmlu_pro / option / likelihood / original|P-M0|64|-0.16278698979591838|[-0.24363042091836734, -0.08657525510204081]|
|primary|d2l|multifieldqa / natural / generation / original|H-R|64|-0.2487481711631328|[-0.30913665856011896, -0.19154729861119715]|
|primary|d2l|multifieldqa / natural / generation / original|H-R|64|-0.2689509349222017|[-0.33246431667043785, -0.20838070615810525]|
|primary|d2l|multifieldqa / natural / generation / original|H-R|64|-0.1609489084357642|[-0.21542227257181368, -0.10874670969476995]|
|primary|d2l|multifieldqa / natural / generation / original|P-M0|64|-0.06875126382943139|[-0.10947871339431423, -0.02798684085636697]|
|primary|d2l|multifieldqa / natural / generation / original|P-W|64|0.0012205705785536018|[-0.030729389259410964, 0.035899881015811104]|
|primary|d2l|qasper / natural / generation / original|H-R|64|-0.16087038048896768|[-0.19166112901688956, -0.13213262119547736]|
|primary|d2l|qasper / natural / generation / original|H-R|64|-0.18907113991996394|[-0.22090834840171, -0.1584742078387843]|
|primary|d2l|qasper / natural / generation / original|H-R|64|-0.12560030239749354|[-0.15551613260325423, -0.09786421503090666]|
|primary|d2l|qasper / natural / generation / original|P-M0|64|-0.07983990997147632|[-0.09396091651574102, -0.06570739359263678]|
|primary|d2l|qasper / natural / generation / original|P-W|64|-0.0006383005620029664|[-0.007354887651682697, 0.0056510910479592525]|
|primary|d2l|synthetic / category / choice / original|H-R|64|-0.439453125|[-0.482421875, -0.396484375]|
|primary|d2l|synthetic / category / choice / original|H-R|64|-0.431640625|[-0.474609375, -0.390625]|
|primary|d2l|synthetic / category / choice / original|H-R|64|-0.28515625|[-0.32421875, -0.24609375]|
|primary|d2l|synthetic / category / choice / original|P-M0|64|0.005859375|[0.0, 0.015625]|
|primary|d2l|synthetic / category / choice / original|P-W|64|0.005859375|[0.0, 0.015625]|
|primary|d2l|synthetic / category / generation / original|H-R|64|-0.880859375|[-0.91796875, -0.841796875]|
|primary|d2l|synthetic / category / generation / original|H-R|64|-0.93359375|[-0.953125, -0.912109375]|
|primary|d2l|synthetic / category / generation / original|H-R|64|-0.583984375|[-0.64453125, -0.525390625]|
|primary|d2l|synthetic / category / generation / original|P-M0|64|0.001953125|[0.0, 0.005859375]|
|primary|d2l|synthetic / category / generation / original|P-W|64|0.001953125|[0.0, 0.005859375]|
|primary|d2l|synthetic / category / paraphrase / original|P-M0|64|0.0|[0.0, 0.0]|
|primary|d2l|synthetic / value / choice / original|H-R|64|-0.7265625|[-0.751953125, -0.701171875]|
|primary|d2l|synthetic / value / choice / original|H-R|64|-0.744140625|[-0.775390625, -0.71484375]|
|primary|d2l|synthetic / value / choice / original|H-R|64|-0.5390625|[-0.5859375, -0.490234375]|
|primary|d2l|synthetic / value / choice / original|P-M0|64|0.001953125|[0.0, 0.005859375]|
|primary|d2l|synthetic / value / choice / original|P-W|64|0.001953125|[0.0, 0.005859375]|
|primary|d2l|synthetic / value / generation / original|H-R|64|-0.92578125|[-0.94921875, -0.8984375]|
|primary|d2l|synthetic / value / generation / original|H-R|64|-0.951171875|[-0.96875, -0.931640625]|
|primary|d2l|synthetic / value / generation / original|H-R|64|-0.736328125|[-0.791015625, -0.6796875]|
|primary|d2l|synthetic / value / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|primary|d2l|synthetic / value / generation / original|P-W|64|0.0|[0.0, 0.0]|
|primary|d2l|synthetic / value / paraphrase / original|P-M0|64|0.0|[0.0, 0.0]|
|primary|ga|multifieldqa / natural / generation / original|H-R|64|0.15059465522098536|[0.07701471132805998, 0.2258988486084177]|
|primary|ga|multifieldqa / natural / generation / original|H-R|64|0.1500050225853809|[0.07303161993978222, 0.23034137680981442]|
|primary|ga|multifieldqa / natural / generation / original|H-R|64|0.1440088853010044|[0.07040161914139721, 0.2173092327509775]|
|primary|ga|multifieldqa / natural / generation / original|P-M0|64|0.08366484055035897|[0.0267671354875039, 0.14088933503872908]|
|primary|ga|multifieldqa / natural / generation / original|P-W|64|0.054896998515893886|[0.0002424442969047834, 0.11051517846575716]|
|primary|ga|qasper / natural / generation / original|H-R|64|0.09924917815525967|[0.06851465541895915, 0.13197611938199796]|
|primary|ga|qasper / natural / generation / original|H-R|64|0.08602628917911563|[0.05408285293106579, 0.11954641524079605]|
|primary|ga|qasper / natural / generation / original|H-R|64|0.11892417318008427|[0.08687400844253208, 0.15482118361006159]|
|primary|ga|qasper / natural / generation / original|P-M0|64|0.124081239971464|[0.08966552783142065, 0.16150491941598266]|
|primary|ga|qasper / natural / generation / original|P-W|64|0.07201753145140063|[0.04133779905025675, 0.10567111844911886]|
|primary|ga|synthetic / category / choice / original|H-R|64|0.380859375|[0.333984375, 0.42578125]|
|primary|ga|synthetic / category / choice / original|H-R|64|0.23828125|[0.181640625, 0.296875]|
|primary|ga|synthetic / category / choice / original|H-R|64|0.48046875|[0.439453125, 0.521484375]|
|primary|ga|synthetic / category / choice / original|P-M0|64|0.14453125|[0.119140625, 0.171875]|
|primary|ga|synthetic / category / choice / original|P-W|64|0.03125|[0.005859375, 0.05859375]|
|primary|ga|synthetic / category / generation / original|H-R|64|-0.03515625|[-0.080078125, 0.0078125]|
|primary|ga|synthetic / category / generation / original|H-R|64|-0.330078125|[-0.38671875, -0.271484375]|
|primary|ga|synthetic / category / generation / original|H-R|64|0.1875|[0.140625, 0.234375]|
|primary|ga|synthetic / category / generation / original|P-M0|64|0.0234375|[0.01171875, 0.037109375]|
|primary|ga|synthetic / category / generation / original|P-W|64|0.013671875|[-0.001953125, 0.03125]|
|primary|ga|synthetic / category / paraphrase / original|P-M0|64|0.01171875|[0.001953125, 0.0234375]|
|primary|ga|synthetic / value / choice / original|H-R|64|0.208984375|[0.18359375, 0.234375]|
|primary|ga|synthetic / value / choice / original|H-R|64|0.173828125|[0.13671875, 0.2109375]|
|primary|ga|synthetic / value / choice / original|H-R|64|0.2421875|[0.21484375, 0.271484375]|
|primary|ga|synthetic / value / choice / original|P-M0|64|0.109375|[0.08984375, 0.130859375]|
|primary|ga|synthetic / value / choice / original|P-W|64|0.0|[-0.02734375, 0.02734375]|
|primary|ga|synthetic / value / generation / original|H-R|64|0.0078125|[-0.017578125, 0.03515625]|
|primary|ga|synthetic / value / generation / original|H-R|64|-0.107421875|[-0.150390625, -0.064453125]|
|primary|ga|synthetic / value / generation / original|H-R|64|0.03515625|[0.015625, 0.0546875]|
|primary|ga|synthetic / value / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|primary|ga|synthetic / value / generation / original|P-W|64|0.0|[0.0, 0.0]|
|primary|ga|synthetic / value / paraphrase / original|P-M0|64|0.0|[0.0, 0.0]|
|primary|lift|multifieldqa / natural / generation / original|H-R|64|0.12672980219139848|[0.022224935724596225, 0.2324183518164273]|
|primary|lift|multifieldqa / natural / generation / original|H-R|64|0.1144473813295318|[0.011070724915811996, 0.2193536390111976]|
|primary|lift|multifieldqa / natural / generation / original|H-R|64|0.1466660545590323|[0.052230970563491824, 0.24061314511465634]|
|primary|lift|multifieldqa / natural / generation / original|P-M0|64|0.21059803932774798|[0.1273868505654491, 0.2990966748918137]|
|primary|lift|multifieldqa / natural / generation / original|P-W|64|0.1514289636305504|[0.071285201978306, 0.2349983124195318]|
|primary|lift|qasper / natural / generation / original|H-R|64|0.10084139206379043|[0.04648087393461121, 0.15951187685327617]|
|primary|lift|qasper / natural / generation / original|H-R|64|0.09277981776262671|[0.03967979243103505, 0.15136058803865224]|
|primary|lift|qasper / natural / generation / original|H-R|64|0.13842823628421194|[0.08870670037815884, 0.19215774263779448]|
|primary|lift|qasper / natural / generation / original|P-M0|64|0.17934642865601122|[0.12458493419433951, 0.23816200443592722]|
|primary|lift|qasper / natural / generation / original|P-W|64|0.15515637858695802|[0.09552477775373623, 0.2195710347951704]|
|primary|lift|synthetic / category / choice / original|H-R|64|-0.0703125|[-0.13671875, -0.001953125]|
|primary|lift|synthetic / category / choice / original|H-R|64|-0.123046875|[-0.1875, -0.05859375]|
|primary|lift|synthetic / category / choice / original|H-R|64|0.134765625|[0.0703125, 0.203125]|
|primary|lift|synthetic / category / choice / original|P-M0|64|0.14453125|[0.11328125, 0.17578125]|
|primary|lift|synthetic / category / choice / original|P-W|64|0.044921875|[0.005859375, 0.08203125]|
|primary|lift|synthetic / category / generation / original|H-R|64|-0.6875|[-0.75390625, -0.619140625]|
|primary|lift|synthetic / category / generation / original|H-R|64|-0.791015625|[-0.849609375, -0.7265625]|
|primary|lift|synthetic / category / generation / original|H-R|64|-0.39453125|[-0.46875, -0.3203125]|
|primary|lift|synthetic / category / generation / original|P-M0|64|0.03515625|[0.013671875, 0.060546875]|
|primary|lift|synthetic / category / generation / original|P-W|64|0.021484375|[-0.005859375, 0.05078125]|
|primary|lift|synthetic / category / paraphrase / original|P-M0|64|0.0234375|[0.0078125, 0.04296875]|
|primary|lift|synthetic / value / choice / original|H-R|64|-0.208984375|[-0.28515625, -0.134765625]|
|primary|lift|synthetic / value / choice / original|H-R|64|-0.251953125|[-0.328125, -0.177734375]|
|primary|lift|synthetic / value / choice / original|H-R|64|-0.056640625|[-0.123046875, 0.0078125]|
|primary|lift|synthetic / value / choice / original|P-M0|64|0.09375|[0.06640625, 0.123046875]|
|primary|lift|synthetic / value / choice / original|P-W|64|0.03515625|[0.001953125, 0.068359375]|
|primary|lift|synthetic / value / generation / original|H-R|64|-0.26171875|[-0.3359375, -0.189453125]|
|primary|lift|synthetic / value / generation / original|H-R|64|-0.34765625|[-0.421875, -0.275390625]|
|primary|lift|synthetic / value / generation / original|H-R|64|-0.171875|[-0.22265625, -0.125]|
|primary|lift|synthetic / value / generation / original|P-M0|64|0.125|[0.095703125, 0.15625]|
|primary|lift|synthetic / value / generation / original|P-W|64|0.125|[0.095703125, 0.15625]|
|primary|lift|synthetic / value / paraphrase / original|P-M0|64|0.11328125|[0.087890625, 0.140625]|
|read_extensions|d2l|answerability / absent / generation / original|P-M0|72|0.0|[0.0, 0.0]|
|read_extensions|d2l|answerability / present_natural / generation / original|P-M0|64|-0.07596184776786245|[-0.09103142624250966, -0.06074802904067206]|
|read_extensions|d2l|answerability / present_value / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|read_extensions|d2l|synthetic_transfer / identifier / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|read_extensions|ga|answerability / absent / generation / original|P-M0|72|0.11805555555555555|[0.059027777777777776, 0.1875]|
|read_extensions|ga|answerability / present_natural / generation / original|P-M0|64|0.11311296255635882|[0.07960793693049709, 0.14853876057289853]|
|read_extensions|ga|answerability / present_value / generation / original|P-M0|64|0.0|[0.0, 0.0]|
|read_extensions|ga|synthetic_transfer / identifier / generation / original|P-M0|64|0.5546875|[0.5, 0.609375]|
|read_extensions|lift|answerability / absent / generation / original|P-M0|72|0.0|[0.0, 0.0]|
|read_extensions|lift|answerability / present_natural / generation / original|P-M0|64|0.1371560550063615|[0.08801296542335961, 0.19023697317913255]|
|read_extensions|lift|answerability / present_value / generation / original|P-M0|64|0.12109375|[0.091796875, 0.154296875]|
|read_extensions|lift|synthetic_transfer / identifier / generation / original|P-M0|64|0.24609375|[0.1796875, 0.31640625]|
|retrieval|d2l|multifieldqa / natural / generation / original|H-R|64|-0.19070582521072402|[-0.2493993430609878, -0.1355559087921917]|
|retrieval|d2l|multifieldqa / natural / generation / original|H-R|64|-0.2609286299956813|[-0.3254375888658656, -0.20055112529081867]|
|retrieval|d2l|multifieldqa / natural / generation / original|H-R|64|-0.20270978163163617|[-0.2641372515002628, -0.145165841001329]|
|retrieval|d2l|multifieldqa / natural / generation / original|H-R|64|-0.2259551467593218|[-0.2842412632707076, -0.16971626249134175]|
|retrieval|d2l|multifieldqa / natural / generation / original|H-R|64|-0.253805167316683|[-0.3145580001298861, -0.19508291915994463]|
|retrieval|d2l|multifieldqa / natural / generation / original|H-R|64|-0.2565761932490036|[-0.32164865620181593, -0.19402176721762876]|
|retrieval|d2l|multifieldqa / natural / generation / original|H-R|64|-0.186726078465329|[-0.24463655467164488, -0.13202111123445856]|
|retrieval|d2l|multifieldqa / natural / generation / original|H-R|64|-0.2248665329230831|[-0.2922265501492469, -0.1599536832421915]|
|retrieval|d2l|multifieldqa / natural / generation / original|H-R|64|-0.21450375557359508|[-0.27858672473204005, -0.1529012832481899]|
|retrieval|d2l|qasper / natural / generation / original|H-R|64|-0.12020643495729558|[-0.14866077547217418, -0.09539416043327842]|
|retrieval|d2l|qasper / natural / generation / original|H-R|64|-0.17296373873504933|[-0.20510378956122785, -0.14223565963483498]|
|retrieval|d2l|qasper / natural / generation / original|H-R|64|-0.11998420765727706|[-0.14959336112163626, -0.09286849655586225]|
|retrieval|d2l|qasper / natural / generation / original|H-R|64|-0.13981957873330852|[-0.16843424887853994, -0.11431054410860413]|
|retrieval|d2l|qasper / natural / generation / original|H-R|64|-0.20838325223746326|[-0.2446505701674461, -0.17299264782069948]|
|retrieval|d2l|qasper / natural / generation / original|H-R|64|-0.1318765544160729|[-0.1584963734176419, -0.10789386060854798]|
|retrieval|d2l|qasper / natural / generation / original|H-R|64|-0.09728716278337296|[-0.12481376533776854, -0.07385174300969077]|
|retrieval|d2l|qasper / natural / generation / original|H-R|64|-0.15377033154154146|[-0.18704748079586123, -0.122118421348666]|
|retrieval|d2l|qasper / natural / generation / original|H-R|64|-0.11123260638584097|[-0.14341077393212814, -0.08189244493770369]|
|retrieval|d2l|synthetic / category / generation / original|H-R|64|-0.9140625|[-0.94140625, -0.88671875]|
|retrieval|d2l|synthetic / category / generation / original|H-R|64|-0.421875|[-0.45703125, -0.38671875]|
|retrieval|d2l|synthetic / category / generation / original|H-R|64|-0.123046875|[-0.154296875, -0.09375]|
|retrieval|d2l|synthetic / category / generation / original|H-R|64|-0.955078125|[-0.970703125, -0.9375]|
|retrieval|d2l|synthetic / category / generation / original|H-R|64|-0.6015625|[-0.640625, -0.5625]|
|retrieval|d2l|synthetic / category / generation / original|H-R|64|-0.16015625|[-0.193359375, -0.126953125]|
|retrieval|d2l|synthetic / category / generation / original|H-R|64|-0.697265625|[-0.736328125, -0.658203125]|
|retrieval|d2l|synthetic / category / generation / original|H-R|64|-0.216796875|[-0.251953125, -0.181640625]|
|retrieval|d2l|synthetic / category / generation / original|H-R|64|-0.046875|[-0.0625, -0.03125]|
|retrieval|d2l|synthetic / value / generation / original|H-R|64|-0.771484375|[-0.826171875, -0.712890625]|
|retrieval|d2l|synthetic / value / generation / original|H-R|64|-0.40625|[-0.4375, -0.375]|
|retrieval|d2l|synthetic / value / generation / original|H-R|64|-0.041015625|[-0.05859375, -0.025390625]|
|retrieval|d2l|synthetic / value / generation / original|H-R|64|-0.7734375|[-0.830078125, -0.712890625]|
|retrieval|d2l|synthetic / value / generation / original|H-R|64|-0.5859375|[-0.6171875, -0.5546875]|
|retrieval|d2l|synthetic / value / generation / original|H-R|64|-0.060546875|[-0.083984375, -0.0390625]|
|retrieval|d2l|synthetic / value / generation / original|H-R|64|-0.646484375|[-0.69921875, -0.58984375]|
|retrieval|d2l|synthetic / value / generation / original|H-R|64|-0.25390625|[-0.283203125, -0.224609375]|
|retrieval|d2l|synthetic / value / generation / original|H-R|64|-0.03515625|[-0.05078125, -0.021484375]|
|retrieval|ga|multifieldqa / natural / generation / original|H-R|64|0.15645271759952942|[0.08589326844624777, 0.22912545640611984]|
|retrieval|ga|multifieldqa / natural / generation / original|H-R|64|0.16445462882810225|[0.09016643948061805, 0.2396129443387077]|
|retrieval|ga|multifieldqa / natural / generation / original|H-R|64|0.16146614552194147|[0.08956308262518603, 0.23271135321089492]|
|retrieval|ga|multifieldqa / natural / generation / original|H-R|64|0.14493274695729627|[0.06125569021237537, 0.2305016480626679]|
|retrieval|ga|multifieldqa / natural / generation / original|H-R|64|0.14929304610032768|[0.06495777730159802, 0.23368992226741325]|
|retrieval|ga|multifieldqa / natural / generation / original|H-R|64|0.13975235702966796|[0.057053770849511416, 0.22383082307899915]|
|retrieval|ga|multifieldqa / natural / generation / original|H-R|64|0.1384289991192757|[0.0709325692902666, 0.20547874185569434]|
|retrieval|ga|multifieldqa / natural / generation / original|H-R|64|0.15001145701007634|[0.07219003918452592, 0.22659967120273256]|
|retrieval|ga|multifieldqa / natural / generation / original|H-R|64|0.14763448534076773|[0.07132147320598473, 0.22232252557151122]|
|retrieval|ga|qasper / natural / generation / original|H-R|64|0.0879735077930159|[0.06249159669211112, 0.11425908737174417]|
|retrieval|ga|qasper / natural / generation / original|H-R|64|0.09469216717018791|[0.060611723528581025, 0.12876492809630036]|
|retrieval|ga|qasper / natural / generation / original|H-R|64|0.08670243847452083|[0.04719970318310541, 0.1324083853521202]|
|retrieval|ga|qasper / natural / generation / original|H-R|64|0.08934776389357965|[0.05962381648720916, 0.11882110322060514]|
|retrieval|ga|qasper / natural / generation / original|H-R|64|0.07355089320733223|[0.041188637996278955, 0.10589852270674227]|
|retrieval|ga|qasper / natural / generation / original|H-R|64|0.08851641235839362|[0.061147346634953165, 0.11906373891124412]|
|retrieval|ga|qasper / natural / generation / original|H-R|64|0.11127150274193523|[0.07942065200129973, 0.15012096163011218]|
|retrieval|ga|qasper / natural / generation / original|H-R|64|0.10891885082850407|[0.07851943932681274, 0.13893211927256838]|
|retrieval|ga|qasper / natural / generation / original|H-R|64|0.09337237212254029|[0.06525381515167437, 0.12287014212362903]|
|retrieval|ga|synthetic / category / generation / original|H-R|64|-0.037109375|[-0.076171875, 0.001953125]|
|retrieval|ga|synthetic / category / generation / original|H-R|64|0.0234375|[-0.015625, 0.0625]|
|retrieval|ga|synthetic / category / generation / original|H-R|64|0.05859375|[0.03125, 0.087890625]|
|retrieval|ga|synthetic / category / generation / original|H-R|64|-0.314453125|[-0.375, -0.2578125]|
|retrieval|ga|synthetic / category / generation / original|H-R|64|-0.201171875|[-0.251953125, -0.150390625]|
|retrieval|ga|synthetic / category / generation / original|H-R|64|-0.021484375|[-0.05859375, 0.015625]|
|retrieval|ga|synthetic / category / generation / original|H-R|64|0.203125|[0.15625, 0.25]|
|retrieval|ga|synthetic / category / generation / original|H-R|64|0.07421875|[0.037109375, 0.111328125]|
|retrieval|ga|synthetic / category / generation / original|H-R|64|0.1171875|[0.083984375, 0.154296875]|
|retrieval|ga|synthetic / value / generation / original|H-R|64|-0.0078125|[-0.029296875, 0.015625]|
|retrieval|ga|synthetic / value / generation / original|H-R|64|0.00390625|[-0.01171875, 0.021484375]|
|retrieval|ga|synthetic / value / generation / original|H-R|64|0.005859375|[0.0, 0.015625]|
|retrieval|ga|synthetic / value / generation / original|H-R|64|-0.142578125|[-0.17578125, -0.109375]|
|retrieval|ga|synthetic / value / generation / original|H-R|64|-0.044921875|[-0.0703125, -0.017578125]|
|retrieval|ga|synthetic / value / generation / original|H-R|64|-0.00390625|[-0.01171875, 0.00390625]|
|retrieval|ga|synthetic / value / generation / original|H-R|64|0.048828125|[0.029296875, 0.068359375]|
|retrieval|ga|synthetic / value / generation / original|H-R|64|0.01953125|[0.0078125, 0.033203125]|
|retrieval|ga|synthetic / value / generation / original|H-R|64|0.005859375|[0.0, 0.015625]|
|retrieval|lift|multifieldqa / natural / generation / original|H-R|64|0.1507443348693082|[0.054546679178807705, 0.2483736210611685]|
|retrieval|lift|multifieldqa / natural / generation / original|H-R|64|0.0975268689799303|[-0.003607642406533308, 0.20000848637993543]|
|retrieval|lift|multifieldqa / natural / generation / original|H-R|64|0.1265896513055976|[0.024819357005888564, 0.23020411783828498]|
|retrieval|lift|multifieldqa / natural / generation / original|H-R|64|0.13083942538677543|[0.025769343450336102, 0.23741743669993268]|
|retrieval|lift|multifieldqa / natural / generation / original|H-R|64|0.15066746778205142|[0.045724301374903534, 0.25625758277190136]|
|retrieval|lift|multifieldqa / natural / generation / original|H-R|64|0.14322805207710876|[0.041984311694311285, 0.24638911639913316]|
|retrieval|lift|multifieldqa / natural / generation / original|H-R|64|0.13023231509597744|[0.03756979973341361, 0.22283651187076334]|
|retrieval|lift|multifieldqa / natural / generation / original|H-R|64|0.10557993939621|[0.007687806515258126, 0.2029363915507003]|
|retrieval|lift|multifieldqa / natural / generation / original|H-R|64|0.1056806083644855|[0.009772412567753982, 0.20122470266306425]|
|retrieval|lift|qasper / natural / generation / original|H-R|64|0.10927649833283046|[0.05965981705342019, 0.16344183960222058]|
|retrieval|lift|qasper / natural / generation / original|H-R|64|0.09581981779294155|[0.043766256928172584, 0.15167541418081124]|
|retrieval|lift|qasper / natural / generation / original|H-R|64|0.0992482364384179|[0.061141272959975415, 0.13865928929581564]|
|retrieval|lift|qasper / natural / generation / original|H-R|64|0.09666283427503322|[0.049000224631369806, 0.14866530193551952]|
|retrieval|lift|qasper / natural / generation / original|H-R|64|0.06771844489204384|[0.016043462802775764, 0.1251786384836175]|
|retrieval|lift|qasper / natural / generation / original|H-R|64|0.0890346196945318|[0.054743723173147414, 0.12400720204950741]|
|retrieval|lift|qasper / natural / generation / original|H-R|64|0.12647871039588868|[0.08230346490136739, 0.17627480310346813]|
|retrieval|lift|qasper / natural / generation / original|H-R|64|0.11065370225645071|[0.0627541907324551, 0.1648091097512829]|
|retrieval|lift|qasper / natural / generation / original|H-R|64|0.11360495053773575|[0.0764720720963174, 0.15369996061191457]|
|retrieval|lift|synthetic / category / generation / original|H-R|64|-0.71484375|[-0.77734375, -0.646484375]|
|retrieval|lift|synthetic / category / generation / original|H-R|64|-0.318359375|[-0.3671875, -0.26953125]|
|retrieval|lift|synthetic / category / generation / original|H-R|64|-0.080078125|[-0.109375, -0.052734375]|
|retrieval|lift|synthetic / category / generation / original|H-R|64|-0.794921875|[-0.8515625, -0.732421875]|
|retrieval|lift|synthetic / category / generation / original|H-R|64|-0.48828125|[-0.546875, -0.4296875]|
|retrieval|lift|synthetic / category / generation / original|H-R|64|-0.109375|[-0.146484375, -0.072265625]|
|retrieval|lift|synthetic / category / generation / original|H-R|64|-0.486328125|[-0.548828125, -0.421875]|
|retrieval|lift|synthetic / category / generation / original|H-R|64|-0.142578125|[-0.1796875, -0.10546875]|
|retrieval|lift|synthetic / category / generation / original|H-R|64|-0.00390625|[-0.029296875, 0.025390625]|
|retrieval|lift|synthetic / value / generation / original|H-R|64|-0.220703125|[-0.279296875, -0.166015625]|
|retrieval|lift|synthetic / value / generation / original|H-R|64|-0.064453125|[-0.107421875, -0.021484375]|
|retrieval|lift|synthetic / value / generation / original|H-R|64|0.052734375|[0.025390625, 0.080078125]|
|retrieval|lift|synthetic / value / generation / original|H-R|64|-0.216796875|[-0.271484375, -0.1640625]|
|retrieval|lift|synthetic / value / generation / original|H-R|64|-0.171875|[-0.2265625, -0.12109375]|
|retrieval|lift|synthetic / value / generation / original|H-R|64|0.05078125|[0.021484375, 0.08203125]|
|retrieval|lift|synthetic / value / generation / original|H-R|64|-0.119140625|[-0.1640625, -0.076171875]|
|retrieval|lift|synthetic / value / generation / original|H-R|64|-0.00390625|[-0.03515625, 0.02734375]|
|retrieval|lift|synthetic / value / generation / original|H-R|64|0.064453125|[0.037109375, 0.09375]|
|variants|d2l|synthetic / category / generation / block0|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / block0|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / block1|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / block1|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / block2|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / block2|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / block3|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / block3|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / factual_edit|P-M0|64|0.001953125|[0.0, 0.005859375]|
|variants|d2l|synthetic / category / generation / factual_edit|P-W|64|0.001953125|[0.0, 0.005859375]|
|variants|d2l|synthetic / category / generation / identical_reencoding|P-M0|64|0.001953125|[0.0, 0.005859375]|
|variants|d2l|synthetic / category / generation / identical_reencoding|P-W|64|0.001953125|[0.0, 0.005859375]|
|variants|d2l|synthetic / category / generation / irrelevant_edit|P-M0|64|0.00390625|[0.0, 0.01171875]|
|variants|d2l|synthetic / category / generation / irrelevant_edit|P-W|64|0.0|[-0.01171875, 0.01171875]|
|variants|d2l|synthetic / category / generation / length128000|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / length128000|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / length16384|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / length16384|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / length32000|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / length32000|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / length64000|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / length64000|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / load128|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / load128|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / load512|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / load512|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / position10|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / position10|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / position50|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / position50|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / position90|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / category / generation / position90|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / block0|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / block0|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / block1|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / block1|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / block2|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / block2|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / block3|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / block3|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / factual_edit|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / factual_edit|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / identical_reencoding|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / identical_reencoding|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / irrelevant_edit|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / irrelevant_edit|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / length128000|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / length128000|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / length16384|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / length16384|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / length32000|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / length32000|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / length64000|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / length64000|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / load128|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / load128|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / load512|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / load512|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / position10|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / position10|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / position50|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / position50|P-W|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / position90|P-M0|64|0.0|[0.0, 0.0]|
|variants|d2l|synthetic / value / generation / position90|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / category / generation / block0|P-M0|64|0.0234375|[0.0, 0.0546875]|
|variants|ga|synthetic / category / generation / block0|P-W|64|0.0078125|[-0.0234375, 0.0390625]|
|variants|ga|synthetic / category / generation / block1|P-M0|64|0.0390625|[0.0078125, 0.0859375]|
|variants|ga|synthetic / category / generation / block1|P-W|64|0.03125|[-0.0078125, 0.078125]|
|variants|ga|synthetic / category / generation / block2|P-M0|64|0.015625|[0.0, 0.0390625]|
|variants|ga|synthetic / category / generation / block2|P-W|64|0.015625|[0.0, 0.0390625]|
|variants|ga|synthetic / category / generation / block3|P-M0|64|0.03125|[0.0, 0.078125]|
|variants|ga|synthetic / category / generation / block3|P-W|64|0.0234375|[-0.015625, 0.0703125]|
|variants|ga|synthetic / category / generation / factual_edit|P-M0|64|0.025390625|[0.01171875, 0.041015625]|
|variants|ga|synthetic / category / generation / factual_edit|P-W|64|0.01171875|[-0.005859375, 0.03125]|
|variants|ga|synthetic / category / generation / identical_reencoding|P-M0|64|0.0234375|[0.01171875, 0.037109375]|
|variants|ga|synthetic / category / generation / identical_reencoding|P-W|64|0.013671875|[-0.001953125, 0.03125]|
|variants|ga|synthetic / category / generation / irrelevant_edit|P-M0|64|0.02734375|[0.013671875, 0.04296875]|
|variants|ga|synthetic / category / generation / irrelevant_edit|P-W|64|0.01171875|[-0.0078125, 0.03125]|
|variants|ga|synthetic / category / generation / length128000|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / category / generation / length128000|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / category / generation / length16384|P-M0|64|0.009765625|[0.001953125, 0.021484375]|
|variants|ga|synthetic / category / generation / length16384|P-W|64|-0.00390625|[-0.021484375, 0.01171875]|
|variants|ga|synthetic / category / generation / length32000|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / category / generation / length32000|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / category / generation / length64000|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / category / generation / length64000|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / category / generation / load128|P-M0|64|0.014973958333333334|[0.0039062499999999996, 0.02994791666666667]|
|variants|ga|synthetic / category / generation / load128|P-W|64|-0.005208333333333332|[-0.022135416666666664, 0.013671874999999998]|
|variants|ga|synthetic / category / generation / load512|P-M0|64|0.05598958333333333|[0.04101562500000001, 0.07096354166666669]|
|variants|ga|synthetic / category / generation / load512|P-W|64|-0.007812500000000002|[-0.02864583333333333, 0.01236979166666667]|
|variants|ga|synthetic / category / generation / position10|P-M0|64|0.009765625|[0.001953125, 0.01953125]|
|variants|ga|synthetic / category / generation / position10|P-W|64|0.001953125|[-0.01171875, 0.013671875]|
|variants|ga|synthetic / category / generation / position50|P-M0|64|0.00390625|[0.0, 0.009765625]|
|variants|ga|synthetic / category / generation / position50|P-W|64|-0.001953125|[-0.013671875, 0.0078125]|
|variants|ga|synthetic / category / generation / position90|P-M0|64|0.00390625|[0.0, 0.009765625]|
|variants|ga|synthetic / category / generation / position90|P-W|64|-0.005859375|[-0.017578125, 0.00390625]|
|variants|ga|synthetic / value / generation / block0|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / block0|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / block1|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / block1|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / block2|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / block2|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / block3|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / block3|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / factual_edit|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / factual_edit|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / identical_reencoding|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / identical_reencoding|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / irrelevant_edit|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / irrelevant_edit|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / length128000|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / length128000|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / length16384|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / length16384|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / length32000|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / length32000|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / length64000|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / length64000|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / load128|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / load128|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / load512|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / load512|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / position10|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / position10|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / position50|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / position50|P-W|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / position90|P-M0|64|0.0|[0.0, 0.0]|
|variants|ga|synthetic / value / generation / position90|P-W|64|0.0|[0.0, 0.0]|
|variants|lift|synthetic / category / generation / block0|P-M0|64|0.015625|[0.0, 0.0390625]|
|variants|lift|synthetic / category / generation / block0|P-W|64|0.015625|[0.0, 0.0390625]|
|variants|lift|synthetic / category / generation / block1|P-M0|64|0.0|[0.0, 0.0]|
|variants|lift|synthetic / category / generation / block1|P-W|64|0.0|[0.0, 0.0]|
|variants|lift|synthetic / category / generation / block2|P-M0|64|0.0|[0.0, 0.0]|
|variants|lift|synthetic / category / generation / block2|P-W|64|0.0|[0.0, 0.0]|
|variants|lift|synthetic / category / generation / block3|P-M0|64|0.0390625|[0.0078125, 0.0859375]|
|variants|lift|synthetic / category / generation / block3|P-W|64|0.0390625|[0.0078125, 0.0859375]|
|variants|lift|synthetic / category / generation / factual_edit|P-M0|64|0.01171875|[0.001953125, 0.025390625]|
|variants|lift|synthetic / category / generation / factual_edit|P-W|64|0.009765625|[-0.001953125, 0.0234375]|
|variants|lift|synthetic / category / generation / identical_reencoding|P-M0|64|0.052734375|[0.025390625, 0.0859375]|
|variants|lift|synthetic / category / generation / identical_reencoding|P-W|64|0.041015625|[0.009765625, 0.076171875]|
|variants|lift|synthetic / category / generation / irrelevant_edit|P-M0|64|0.013671875|[0.00390625, 0.02734375]|
|variants|lift|synthetic / category / generation / irrelevant_edit|P-W|64|0.00390625|[-0.01171875, 0.021484375]|
|variants|lift|synthetic / category / generation / length128000|P-M0|64|0.00390625|[0.0, 0.009765625]|
|variants|lift|synthetic / category / generation / length128000|P-W|64|0.00390625|[0.0, 0.009765625]|
|variants|lift|synthetic / category / generation / length16384|P-M0|64|0.03125|[0.013671875, 0.05078125]|
|variants|lift|synthetic / category / generation / length16384|P-W|64|0.029296875|[0.01171875, 0.05078125]|
|variants|lift|synthetic / category / generation / length32000|P-M0|64|0.007161458333333335|[0.0026041666666666665, 0.013020833333333332]|
|variants|lift|synthetic / category / generation / length32000|P-W|64|0.007161458333333335|[0.0026041666666666665, 0.013020833333333332]|
|variants|lift|synthetic / category / generation / length64000|P-M0|64|0.01171875|[0.0, 0.02734375]|
|variants|lift|synthetic / category / generation / length64000|P-W|64|0.00390625|[-0.01171875, 0.021484375]|
|variants|lift|synthetic / category / generation / load128|P-M0|64|0.053385416666666664|[0.03515624999999999, 0.07421874999999999]|
|variants|lift|synthetic / category / generation / load128|P-W|64|0.04492187499999999|[0.026041666666666664, 0.06575520833333333]|
|variants|lift|synthetic / category / generation / load512|P-M0|64|0.111328125|[0.07421875, 0.15299479166666663]|
|variants|lift|synthetic / category / generation / load512|P-W|64|0.08854166666666667|[0.05013020833333333, 0.13085937500000003]|
|variants|lift|synthetic / category / generation / position10|P-M0|64|0.029296875|[0.009765625, 0.052734375]|
|variants|lift|synthetic / category / generation / position10|P-W|64|0.025390625|[0.005859375, 0.048828125]|
|variants|lift|synthetic / category / generation / position50|P-M0|64|0.03125|[0.015625, 0.05078125]|
|variants|lift|synthetic / category / generation / position50|P-W|64|0.02734375|[0.009765625, 0.046875]|
|variants|lift|synthetic / category / generation / position90|P-M0|64|0.015625|[0.005859375, 0.02734375]|
|variants|lift|synthetic / category / generation / position90|P-W|64|0.015625|[0.005859375, 0.02734375]|
|variants|lift|synthetic / value / generation / block0|P-M0|64|0.2578125|[0.1875, 0.328125]|
|variants|lift|synthetic / value / generation / block0|P-W|64|0.2578125|[0.1875, 0.328125]|
|variants|lift|synthetic / value / generation / block1|P-M0|64|0.2109375|[0.140625, 0.2890625]|
|variants|lift|synthetic / value / generation / block1|P-W|64|0.2109375|[0.140625, 0.2890625]|
|variants|lift|synthetic / value / generation / block2|P-M0|64|0.1171875|[0.0625, 0.1796875]|
|variants|lift|synthetic / value / generation / block2|P-W|64|0.1171875|[0.0625, 0.1796875]|
|variants|lift|synthetic / value / generation / block3|P-M0|64|0.21875|[0.140625, 0.3046875]|
|variants|lift|synthetic / value / generation / block3|P-W|64|0.21875|[0.140625, 0.3046875]|
|variants|lift|synthetic / value / generation / factual_edit|P-M0|64|0.1328125|[0.099609375, 0.16796875]|
|variants|lift|synthetic / value / generation / factual_edit|P-W|64|0.1328125|[0.099609375, 0.16796875]|
|variants|lift|synthetic / value / generation / identical_reencoding|P-M0|64|0.125|[0.0859375, 0.171875]|
|variants|lift|synthetic / value / generation / identical_reencoding|P-W|64|0.125|[0.0859375, 0.171875]|
|variants|lift|synthetic / value / generation / irrelevant_edit|P-M0|64|0.158203125|[0.119140625, 0.201171875]|
|variants|lift|synthetic / value / generation / irrelevant_edit|P-W|64|0.158203125|[0.119140625, 0.201171875]|
|variants|lift|synthetic / value / generation / length128000|P-M0|64|0.029296875|[0.013671875, 0.046875]|
|variants|lift|synthetic / value / generation / length128000|P-W|64|0.029296875|[0.013671875, 0.046875]|
|variants|lift|synthetic / value / generation / length16384|P-M0|64|0.17578125|[0.134765625, 0.21875]|
|variants|lift|synthetic / value / generation / length16384|P-W|64|0.17578125|[0.134765625, 0.21875]|
|variants|lift|synthetic / value / generation / length32000|P-M0|64|0.13736979166666666|[0.111328125, 0.16601562499999997]|
|variants|lift|synthetic / value / generation / length32000|P-W|64|0.13736979166666666|[0.111328125, 0.16601562499999997]|
|variants|lift|synthetic / value / generation / length64000|P-M0|64|0.095703125|[0.068359375, 0.123046875]|
|variants|lift|synthetic / value / generation / length64000|P-W|64|0.095703125|[0.068359375, 0.123046875]|
|variants|lift|synthetic / value / generation / load128|P-M0|64|0.10481770833333329|[0.08007812500000001, 0.13151041666666663]|
|variants|lift|synthetic / value / generation / load128|P-W|64|0.10481770833333329|[0.08007812500000001, 0.13151041666666663]|
|variants|lift|synthetic / value / generation / load512|P-M0|64|0.06445312499999999|[0.04687500000000001, 0.08333333333333333]|
|variants|lift|synthetic / value / generation / load512|P-W|64|0.06445312499999999|[0.04687500000000001, 0.08333333333333333]|
|variants|lift|synthetic / value / generation / position10|P-M0|64|0.232421875|[0.1953125, 0.271484375]|
|variants|lift|synthetic / value / generation / position10|P-W|64|0.232421875|[0.1953125, 0.271484375]|
|variants|lift|synthetic / value / generation / position50|P-M0|64|0.162109375|[0.125, 0.201171875]|
|variants|lift|synthetic / value / generation / position50|P-W|64|0.162109375|[0.125, 0.201171875]|
|variants|lift|synthetic / value / generation / position90|P-M0|64|0.171875|[0.13671875, 0.2109375]|
|variants|lift|synthetic / value / generation / position90|P-W|64|0.171875|[0.13671875, 0.2109375]|

## Interpretation limits

These are recipe-level comparisons. A low score does not establish that LoRA cannot represent the information. C/O reading, recognition, and NLL controls must be considered before interpreting a bottleneck. Merger parameters must be frozen using development data. Natural released-writer exposure is not established. EntiGraph uses its specified Llama3 base/adapted pair and is reported separately in reports/entigraph/results.json when available.

Official implementations and local construction/training are listed in `configs/implementation_registry.json`. Exact active and superseded jobs are in `reports/analysis_round1_pipeline.json`. Remaining required work is listed in `reports/implementation_status.md`.

Preservation confidence intervals require crossed resampling over memory and probe questions. The relevant interval must exclude degradation larger than3 percentage points before a no-material-harm claim; partial completion remains a limitation.

## Cross-axis paired results

| Axis | Method | Contrast | Families | Difference or joint success |95% interval|
|---|---|---|---:|---:|---|
|length_scaling|ga|length32000 - original|64|0.0|[0.0, 0.0]|
|fact_load|ga|load512 - length32000|64|0.0|[0.0, 0.0]|
|irrelevant_change|ga|irrelevant_edit - original|64|0.0|[0.0, 0.0]|
|identical_source_reencoding|ga|identical_reencoding - original|64|0.0|[0.0, 0.0]|
|position|ga|position90 - position10|64|0.0|[0.0, 0.0]|
|sensitivity|ga|joint_original_and_new_value_success|64|0.0|[0.0, 0.0]|
|sensitivity|ga|unchanged_anchor_accuracy_change|64|0.0|[0.0, 0.0]|
|partition_robustness|ga|shifted - native16K|64|0.0|[0.0, 0.0]|
|read_format_transfer|ga|paraphrase - direct|64|0.0|[0.0, 0.0]|
|controlled_integration|ga|across - within|31|0.0|[0.0, 0.0]|
|controlled_integration|ga|across - within|64|0.015625|[0.0, 0.046875]|
|controlled_integration|ga|across - within|64|0.0|[0.0, 0.0]|
|length_scaling|d2l|length32000 - original|64|0.0|[0.0, 0.0]|
|fact_load|d2l|load512 - length32000|64|0.0|[0.0, 0.0]|
|irrelevant_change|d2l|irrelevant_edit - original|64|0.0|[0.0, 0.0]|
|identical_source_reencoding|d2l|identical_reencoding - original|64|0.0|[0.0, 0.0]|
|position|d2l|position90 - position10|64|0.0|[0.0, 0.0]|
|sensitivity|d2l|joint_original_and_new_value_success|64|0.0|[0.0, 0.0]|
|sensitivity|d2l|unchanged_anchor_accuracy_change|64|0.0|[0.0, 0.0]|
|partition_robustness|d2l|shifted - native16K|64|0.0|[0.0, 0.0]|
|read_format_transfer|d2l|paraphrase - direct|64|0.0|[0.0, 0.0]|
|controlled_integration|d2l|across - within|31|0.0|[0.0, 0.0]|
|controlled_integration|d2l|across - within|64|0.0|[0.0, 0.0]|
|controlled_integration|d2l|across - within|64|0.0|[0.0, 0.0]|
|length_scaling|lift|length32000 - original|64|0.00390625|[-0.03515625, 0.044921875]|
|fact_load|lift|load512 - length32000|64|-0.07714646464646466|[-0.11957465277777776, -0.03589409722222223]|
|irrelevant_change|lift|irrelevant_edit - original|64|0.033203125|[-0.00390625, 0.072265625]|
|identical_source_reencoding|lift|identical_reencoding - original|64|0.0|[-0.04296875, 0.044921875]|
|position|lift|position90 - position10|64|-0.265625|[-0.40625, -0.125]|
|sensitivity|lift|joint_original_and_new_value_success|64|0.078125|[0.015625, 0.15625]|
|sensitivity|lift|unchanged_anchor_accuracy_change|64|0.02232142857142857|[-0.011160714285714284, 0.05580357142857141]|
|partition_robustness|lift|shifted - native16K|0|None|None|
|read_format_transfer|lift|paraphrase - direct|64|-0.01171875|[-0.029296875, 0.00390625]|
|optimizer_seed|lift|seed43 - seed42|64|0.00927734375|[-0.0068359375, 0.02587890625]|
|optimizer_seed|lift|seed44 - seed42|64|0.0029296875|[-0.017578125, 0.02294921875]|
|controlled_integration|lift|across - within|31|0.1935483870967742|[-0.03225806451612903, 0.41935483870967744]|
|controlled_integration|lift|across - within|64|-0.328125|[-0.453125, -0.21875]|
|controlled_integration|lift|across - within|64|0.078125|[-0.046875, 0.203125]|

Composition, native maintenance, conditional integration and cost records are included in the accompanying JSON. Missing results remain explicit.
