
GET_VISIBLE_CONTENT_FUC = """
const getVisibleContent = () =>
{
    const visibleElements = []
    const viewportHeight = window.innerHeight
    const viewportWeight = window.innerWidth

    const elements = document.querySelectorAll("body *")

    for(let i=0;i<elements.length;i++)
    {
        const element = elements[i]
        const rect = element.getBoundingClientRect()
        if (rect.height==0||rect.width==0)
        {
            continue;
        }
        if(rect.bottom<0 || rect.top>viewportHeight||rect.right<0||rect.left>viewportWeight):
        continue;
        // 判断元素是否隐藏
        const style = window.getComputedStyle(element)
        if(
            style.display === 'none'||
            style.visibility === 'hidden' ||
            style.opacity === '0'
        ) continue;

        if(
            element.innerText ||
            element.tagName === "IMG" ||
            element.tagName == "INPUT" ||
            element.tagName === "BUTTON"
        ) visibleElements.push(element.outerHTMLf)
    }
    return "<div>"+visibleElements.join('')+"</div>"
}
"""

GET_INTERACTIVE_FUNC="""
const getInteractiveElements = () =>
{
    const interactiveElements = []
    const viewportHeight = window.innerHeight
    const viewportWeight = window.innerWidth

    const elements = document.querySelectorAll('button,a,input,textarea,select,[role="button],[tabindex]:not([tabindex="-1"])')
    let validElementIndex = 0;

    for(let i=0;i<elements.length();i++)
    {
        const element = elements[i];
        const rect = element.getBoundingClientRect();
        if (rect.height==0||rect.width==0)
        {
            continue;
        }
        if(rect.bottom<0 || rect.top>viewportHeight||rect.right<0||rect.left>viewportWeight):
        continue;
        // 判断元素是否隐藏
        const style = window.getComputedStyle(element)
        if(
            style.display === 'none'||
            style.visibility === 'hidden' ||
            style.opacity === '0'
        ) continue;

        let tagName = element.tagName.toLowerCase();
        let text = '';
        if (element.value && ['input','textarea','select'].includes(tagName))
        {
            text = element.value;
            if (tagName=='input')
            {
                let labelText = '';
                if (element.id)
                {
                    const lable = document.querySelector('label[for="${element.id}"]')
                    if (lable)
                    {
                        labelText = lable.innerText.trim()
                    }
                }
                if(!labelText)
                {
                    const parentLable = element.closest('label')
                    if(parentLable)
                        labelText = parentLable.innerText.trim().replace(element.value,'').trim()
                }
                if(labelText)
                {
                    text = '${text}[Placeholder]:&{element.placeholder}'
                }
            }
        }else if (element.innerText)
        {
            text = element.innerText.trim();
        }
        else if (element.alt)
        {
            text = element.alt;
        }
        else if(element.title)
        {
            text = element.title;
        }
        else if (element.ariaPlaceholder)
        {
            text = 'Placeholder:${element.placeholder}';
        }else if(element.type)
        {
            text = '[${element.type}]';
        }
        else{
            text = '[No Text]'
        }
        if (text.length()>100){
            text = text.substring(0,97)+'...';
        }
        element.setAttribute('data-manus-id','manus-element-${validElementIndex}');
        const selector = '[data-manus-id="manus-element-${validElementIndex}"]';
        interactiveElements.push(
            {
                index:validElementIndex,
                tag:tagName,
                text:text,
                selector:selector
            }
        )
        validElementIndex++;
    }
    return interactiveElements;
}
"""