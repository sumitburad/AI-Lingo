import sys, main, time
words={w['term']:w for w in main.word_list()}
def show(d):
    for k,x in enumerate(d['scenes'],1):
        print(f"   {k} [{x.get('visual')}] {main.one_line(x['heading'],60)} | {main.one_line(x['body'],110)}"); print('     ',main.one_line(x['narration'],260))
    print('   CAPTION:',main.one_line(main.lesson_caption(d),900))
for t in sys.argv[1:]:
    e=words[t]; print('=====',t,flush=True); t0=time.time()
    try:
        d,_=main.lesson_draft(e); show(d); p,i=main.check_lesson(d,e); print('   VERDICT',p,i,flush=True)
        if not p and i:
            d,_=main.repair_lesson(d,e,i); show(d); print('   VERDICT AFTER REPAIR',*main.check_lesson(d,e),flush=True)
    except RuntimeError as x: print('   ERROR',main.one_line(x,200),flush=True)
    print('   took',round(time.time()-t0),'s; backup in use:',main.BACKUP_IN_USE,flush=True)
