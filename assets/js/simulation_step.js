// Trusted local presentation only: no queries, events, observer or animation controller.
export default function({parentElement,data}) {
 const host=parentElement.querySelector('.sm-step-host');
 if(host._html!==data.html){host.innerHTML=data.html;host._html=data.html;}
}
