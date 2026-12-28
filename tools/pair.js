(() => {
  const f=document.querySelector('.journal-pair form');
  if (!f) return;
  const ja=document.documentElement.lang.startsWith('ja');
  const [a,b]=f.querySelectorAll('select');
  const refresh=()=>{
    for (const el of [a,b]) {
      const {score,date}=el.selectedOptions[0].dataset;
      el.nextElementSibling.textContent=score+' / 100　 ·　'+date;
    }
    const same=a.value===b.value;
    f.querySelector('span').textContent=same?(ja?'異なる2社を選んでください。':'Choose two different companies.'):'';
    f.querySelector('button').disabled=same;
  };
  f.addEventListener('change',refresh);
  window.addEventListener('pageshow',refresh);
  refresh();
})();
