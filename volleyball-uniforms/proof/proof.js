// Draft only: nothing here is sent or paid. The real page needs a saved order behind its link.
{
const $=i=>document.getElementById(i),say=t=>{$('am').hidden=false;$('am').textContent=t};
$('ap').onclick=()=>say($('ok').checked?'Draft only. Payment would open here.':'Tick the box first, once you have checked everything.');
$('ch').onclick=()=>{$('cb').hidden=false;$('ct').focus()};
$('cs').onclick=()=>say($('ct').value.trim()?'Draft only. Your change was not sent.':'Tell us what to change first.');
}
