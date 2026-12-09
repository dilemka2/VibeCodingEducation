# Ten common anchor questions and five language-specific questions per form.
COMMON=[0,1,10,11,15,16,20,22,25,26]
# Each row: code fragment, correct answer, three distractors. Parallel forms vary literals.
TEMPLATES={
'python':['print({a} + {b} * 2)','print(len([1, 2, {a}]))','print({a} > {b})','print(list(range({a})))','print("{a}" + "{b}")'],
'javascript':['console.log({a} + {b} * 2);','console.log([1, 2, {a}].length);','console.log({a} > {b});','console.log([0, 1, 2].map(x => x + {a}));','console.log("{a}" + "{b}");'],
 'typescript':['const x: number = {a} + {b} * 2;\nconsole.log(x);','const xs: number[] = [1, 2, {a}];\nconsole.log(xs.length);','const ok: boolean = {a} > {b};\nconsole.log(ok);','console.log([0, 1, 2].map((x: number) => x + {a}));','const x: string = "{a}" + "{b}";\nconsole.log(x);'],
'c':['printf("%d", {a} + {b} * 2);','int xs[] = {1, 2, {a}};\nprintf("%zu", sizeof(xs)/sizeof(xs[0]));','printf("%d", {a} > {b});','for(int i=0;i<{a};i++) printf("%d ",i);','printf("%d", {a} % {b});'],
'cpp':['std::cout << ({a} + {b} * 2);','std::vector<int> xs = {1, 2, {a}};\nstd::cout << xs.size();','std::cout << ({a} > {b});','for(int i=0;i<{a};i++) std::cout << i << " ";','std::cout << (std::string("{a}") + "{b}");'],
'java':['System.out.println({a} + {b} * 2);','int[] xs = {1, 2, {a}};\nSystem.out.println(xs.length);','System.out.println({a} > {b});','for(int i=0;i<{a};i++) System.out.print(i + " ");','System.out.println("{a}" + "{b}");'],
'csharp':['Console.WriteLine({a} + {b} * 2);','int[] xs = {1, 2, {a}};\nConsole.WriteLine(xs.Length);','Console.WriteLine({a} > {b});','for(int i=0;i<{a};i++) Console.Write(i + " ");','Console.WriteLine("{a}" + "{b}");'],
'php':['echo {a} + {b} * 2;','echo count([1, 2, {a}]);','echo (int)({a} > {b});','for($i=0;$i<{a};$i++) echo $i . " ";','echo "{a}" . "{b}";'],
'go':['fmt.Println({a} + {b} * 2)','fmt.Println(len([]int{1, 2, {a}}))','fmt.Println({a} > {b})','for i := 0; i < {a}; i++ { fmt.Print(i, " ") }','fmt.Println("{a}" + "{b}")'],
'general':['OUTPUT {a} + {b} * 2','OUTPUT LENGTH([1, 2, {a}])','OUTPUT ({a} > {b})','FOR i FROM 0 TO {a}-1: OUTPUT i','OUTPUT CONCAT("{a}", "{b}")']}
def code_items(language,phase,lang):
    a,b=(3,2) if phase=='pre' else (4,3)
    snippets=TEMPLATES.get(language,TEMPLATES['general']); truth='1' if language in ('c','cpp','php') else 'True' if language in ('python','csharp') else 'true'
    false='0' if truth=='1' else 'False' if truth=='True' else 'false'
    loop=', '.join(map(str,range(a))); loopwrong=', '.join(map(str,range(1,a+1)))
    if language in ('javascript','typescript'): loop=', '.join(map(str,range(a,a+3)));loopwrong='0, 1, 2'
    last=[str(a%b),str(a+b),str(a*b),str(b)] if language=='c' else [str(a)+str(b),str(a+b),str(b)+str(a),str(a*b)]
    opts=[[str(a+b*2),str((a+b)*2),str(a+b),str(a*b)],['3','2','4','0'],[truth,false,'2','null'],[loop,loopwrong,str(a),'0'],last]
    # Avoid duplicate distractors in either parallel form.
    for row in opts:
        for i in range(1,4):
            if row[i] in row[:i]: row[i]=next(x for x in ['-1','10','99','1, 0'] if x not in row)
    stem='Який результат? (вважай необхідні імпорти наявними)' if lang=='uk' else 'What is the output? (assume required imports are present)'
    return [(stem+'\n'+x.replace('{a}',str(a)).replace('{b}',str(b)),o) for x,o in zip(snippets,opts)]
